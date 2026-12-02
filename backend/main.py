
import os
import re
import time
import signal
import shutil
import tempfile
import subprocess
import threading
import asyncio
import pty
import select

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel


# =========================================================
# APP CONFIGURATION
# =========================================================

app = FastAPI(title="EcoCode API")

# LOCAL mode enables code execution.
# PRODUCTION mode disables public code execution.
ECOCODE_MODE = os.getenv("ECOCODE_MODE", "local").lower()

IS_PRODUCTION = ECOCODE_MODE == "production"

active_processes = {}
process_lock = threading.Lock()


# =========================================================
# CORS
# =========================================================

frontend_url = os.getenv(
    "FRONTEND_URL",
    "https://eco-code-nu.vercel.app"
)

allowed_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    frontend_url
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


# =========================================================
# REQUEST MODELS
# =========================================================

class CodeRequest(BaseModel):
    code: str
    input: str = ""
    language: str
    execution_id: str = ""


class AnalyzeRequest(BaseModel):
    code: str
    language: str
    execution_time: float = 0
    memory_used: float = 0


# =========================================================
# ROOT / HEALTH
# =========================================================

@app.get("/")
def home():
    return {
        "message": "EcoCode backend is running",
        "mode": ECOCODE_MODE,
        "execution_enabled": not IS_PRODUCTION
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "mode": ECOCODE_MODE
    }


# =========================================================
# HELPERS
# =========================================================

def get_memory_mb(stderr_text):
    match = re.search(
        r"(\d+)\s+maximum resident set size",
        stderr_text,
        re.IGNORECASE
    )

    if match:
        memory_bytes = int(match.group(1))
        return round(memory_bytes / (1024 * 1024), 2)

    return 0


def execution_disabled():
    if IS_PRODUCTION:
        raise HTTPException(
            status_code=403,
            detail="Code execution is disabled on the public demo."
        )


# =========================================================
# RUN CODE - LOCAL MODE ONLY
# =========================================================

@app.post("/run")
def run_code(request: CodeRequest):

    execution_disabled()

    code = request.code
    language = request.language
    user_input = request.input

    supported_languages = [
        "C",
        "C++",
        "Python",
        "Java",
        "JavaScript"
    ]

    if language not in supported_languages:
        return {
            "status": "error",
            "error": "Unsupported language.",
            "execution_time": 0,
            "memory_used": 0
        }

    temp_dir = tempfile.mkdtemp()
    start_time = time.perf_counter()

    try:

        # -------------------------------------------------
        # C++
        # -------------------------------------------------

        if language == "C++":

            source_file = os.path.join(temp_dir, "main.cpp")
            executable = os.path.join(temp_dir, "main")

            with open(source_file, "w", encoding="utf-8") as file:
                file.write(code)

            compile_result = subprocess.run(
                [
                    "g++",
                    "-std=c++17",
                    source_file,
                    "-o",
                    executable
                ],
                capture_output=True,
                text=True,
                timeout=10
            )

            if compile_result.returncode != 0:
                return {
                    "status": "compile_error",
                    "output": compile_result.stderr,
                    "execution_time": 0,
                    "memory_used": 0
                }

            command = [executable]


        # -------------------------------------------------
        # C
        # -------------------------------------------------

        elif language == "C":

            source_file = os.path.join(temp_dir, "main.c")
            executable = os.path.join(temp_dir, "main")

            with open(source_file, "w", encoding="utf-8") as file:
                file.write(code)

            compile_result = subprocess.run(
                [
                    "gcc",
                    source_file,
                    "-o",
                    executable
                ],
                capture_output=True,
                text=True,
                timeout=10
            )

            if compile_result.returncode != 0:
                return {
                    "status": "compile_error",
                    "output": compile_result.stderr,
                    "execution_time": 0,
                    "memory_used": 0
                }

            command = [executable]


        # -------------------------------------------------
        # PYTHON
        # -------------------------------------------------

        elif language == "Python":

            source_file = os.path.join(temp_dir, "main.py")

            with open(source_file, "w", encoding="utf-8") as file:
                file.write(code)

            command = [
                "python3",
                source_file
            ]


        # -------------------------------------------------
        # JAVASCRIPT
        # -------------------------------------------------

        elif language == "JavaScript":

            source_file = os.path.join(temp_dir, "main.js")

            with open(source_file, "w", encoding="utf-8") as file:
                file.write(code)

            command = [
                "node",
                source_file
            ]


        # -------------------------------------------------
        # JAVA
        # -------------------------------------------------

        elif language == "Java":

            source_file = os.path.join(temp_dir, "Main.java")

            with open(source_file, "w", encoding="utf-8") as file:
                file.write(code)

            compile_result = subprocess.run(
                [
                    "javac",
                    source_file
                ],
                capture_output=True,
                text=True,
                timeout=10
            )

            if compile_result.returncode != 0:
                return {
                    "status": "compile_error",
                    "output": compile_result.stderr,
                    "execution_time": 0,
                    "memory_used": 0
                }

            command = [
                "java",
                "-cp",
                temp_dir,
                "Main"
            ]


        # -------------------------------------------------
        # EXECUTION
        # -------------------------------------------------

        process = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
            cwd=temp_dir
        )

        execution_id = (
            request.execution_id
            or str(id(process))
        )

        with process_lock:
            active_processes[execution_id] = process

        try:

            stdout, stderr = process.communicate(
                input=user_input,
                timeout=5
            )

        except subprocess.TimeoutExpired:

            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass

            stdout, stderr = process.communicate()

            return {
                "status": "timeout",
                "output": "Program exceeded the 5 second execution limit.",
                "execution_time": round(
                    time.perf_counter() - start_time,
                    4
                ),
                "memory_used": get_memory_mb(stderr)
            }

        finally:

            with process_lock:
                active_processes.pop(execution_id, None)


        execution_time = round(
            time.perf_counter() - start_time,
            4
        )

        memory_used = get_memory_mb(stderr)

        # -------------------------------------------------
        # SUCCESS
        # -------------------------------------------------

        if process.returncode == 0:

            return {
                "status": "success",
                "output": stdout,
                "execution_time": execution_time,
                "memory_used": memory_used
            }


        # -------------------------------------------------
        # RUNTIME ERROR
        # -------------------------------------------------

        return {
            "status": "runtime_error",
            "output": stdout,
            "error": stderr,
            "execution_time": execution_time,
            "memory_used": memory_used
        }


    except subprocess.TimeoutExpired:

        return {
            "status": "timeout",
            "output": "Compilation exceeded the time limit.",
            "execution_time": 10,
            "memory_used": 0
        }


    except Exception as error:

        return {
            "status": "error",
            "error": str(error),
            "execution_time": 0,
            "memory_used": 0
        }


    finally:

        shutil.rmtree(
            temp_dir,
            ignore_errors=True
        )


# =========================================================
# STOP EXECUTION
# =========================================================

@app.post("/stop/{execution_id}")
def stop_execution(execution_id: str):

    execution_disabled()

    with process_lock:
        process = active_processes.get(execution_id)

    if process is None or process.poll() is not None:

        return {
            "status": "not_running",
            "message": "No active process found."
        }

    try:

        os.killpg(
            process.pid,
            signal.SIGKILL
        )

        return {
            "status": "stopped",
            "message": "Program process terminated."
        }

    except ProcessLookupError:

        return {
            "status": "not_running",
            "message": "Process already finished."
        }


# =========================================================
# ANALYZE CODE
# =========================================================

@app.post("/analyze")
def analyze_code(request: AnalyzeRequest):

    code = request.code or ""
    language = request.language

    # Remove comments before heuristic analysis.
    cleaned = code

    if language in ("C", "C++", "Java", "JavaScript"):

        cleaned = re.sub(
            r"/\*.*?\*/",
            " ",
            cleaned,
            flags=re.S
        )

        cleaned = re.sub(
            r"//.*",
            " ",
            cleaned
        )

    elif language == "Python":

        cleaned = re.sub(
            r"#.*",
            " ",
            cleaned
        )


    # -----------------------------------------------------
    # BASIC SOURCE METRICS
    # -----------------------------------------------------

    lines = [
        line
        for line in code.splitlines()
        if line.strip()
    ]

    line_count = len(lines)
    character_count = len(code)


    # -----------------------------------------------------
    # LOOP DETECTION
    # -----------------------------------------------------

    loop_patterns = r"\b(for|while|do)\b"

    loops = len(
        re.findall(
            loop_patterns,
            cleaned
        )
    )

    loop_lines = [
        i
        for i, line in enumerate(cleaned.splitlines())
        if re.search(
            r"\b(for|while)\b",
            line
        )
    ]

    nested_loops = 0

    for i, first in enumerate(loop_lines):

        if any(
            second - first <= 5
            for second in loop_lines[i + 1:]
        ):

            nested_loops += 1


    # -----------------------------------------------------
    # OUTPUT OPERATIONS
    # -----------------------------------------------------

    output_pattern = (
        r"\b(print|printf|puts|cout|console\.log|"
        r"println|System\.out)\b"
    )

    output_operations = len(
        re.findall(
            output_pattern,
            cleaned
        )
    )


    # -----------------------------------------------------
    # DYNAMIC MEMORY
    # -----------------------------------------------------

    dynamic_memory = len(
        re.findall(
            r"\b(new|malloc|calloc|realloc)\b",
            cleaned
        )
    )


    # -----------------------------------------------------
    # FUNCTION DETECTION
    # -----------------------------------------------------

    function_names = []

    if language == "Python":

        function_names = re.findall(
            r"^\s*def\s+(\w+)\s*\(",
            cleaned,
            flags=re.M
        )

    elif language in ("C", "C++"):

        function_names = re.findall(
            r"(?:^|\n)\s*[\w:\*&<>]+\s+"
            r"(\w+)\s*\([^;]*\)\s*\{",
            cleaned
        )

    elif language == "Java":

        function_names = re.findall(
            r"(?:public|private|protected|static|\s)+"
            r"[\w<>\[\]]+\s+(\w+)\s*\([^)]*\)\s*\{",
            cleaned
        )

    elif language == "JavaScript":

        function_names = re.findall(
            r"function\s+(\w+)\s*\(|"
            r"(?:const|let|var)\s+(\w+)\s*="
            r"\s*\([^)]*\)\s*=>",
            cleaned
        )

        function_names = [
            name
            for group in function_names
            for name in group
            if name
        ]


    # -----------------------------------------------------
    # RECURSION
    # -----------------------------------------------------

    recursion_count = 0

    for name in set(function_names):

        if len(
            re.findall(
                rf"\b{re.escape(name)}\s*\(",
                cleaned
            )
        ) >= 2:

            recursion_count += 1

    function_count = len(
        set(function_names)
    )


    # -----------------------------------------------------
    # CONDITIONALS
    # -----------------------------------------------------

    conditionals = len(
        re.findall(
            r"\b(if|else|switch|case|elif)\b",
            cleaned
        )
    )


    # -----------------------------------------------------
    # COMPLEXITY HEURISTIC
    # -----------------------------------------------------

    complexity = "Likely O(1) / no obvious iteration"

    if nested_loops > 0:

        complexity = (
            "Potential O(n²)+ pattern "
            "(nested loops detected)"
        )

    elif recursion_count > 0 and loops > 0:

        complexity = (
            "Iteration + recursion detected; "
            "inspect algorithm"
        )

    elif recursion_count > 0:

        complexity = (
            "Recursive pattern detected; "
            "complexity depends on calls"
        )

    elif loops > 0:

        complexity = (
            "Potential O(n) pattern "
            "(loop detected)"
        )


    # -----------------------------------------------------
    # EFFICIENCY SCORE
    # -----------------------------------------------------

    score = 100

    issues = []
    suggestions = []
    deductions = []


    def deduct(points, issue, suggestion):

        nonlocal score

        score -= points

        deductions.append({
            "points": points,
            "reason": issue
        })

        issues.append(issue)
        suggestions.append(suggestion)


    if nested_loops:

        deduct(
            20,
            "Nested-loop pattern detected; may increase work as input grows.",
            "Check whether nested iteration can be reduced, or use a lookup structure or algorithm with fewer repeated scans."
        )


    if recursion_count:

        deduct(
            8,
            "Recursive function pattern detected.",
            "Review recursion depth and repeated work; consider memoization or an iterative approach when appropriate."
        )


    if loops >= 4:

        deduct(
            8,
            "Many loop constructs detected.",
            "Look for repeated passes over the same data and combine passes when it remains clear and correct."
        )


    if output_operations >= 8:

        deduct(
            8,
            "Frequent output/logging operations detected.",
            "Avoid frequent console output inside large loops; log only necessary information."
        )


    if dynamic_memory >= 3:

        deduct(
            8,
            "Several dynamic-memory indicators detected.",
            "Review allocation lifetime and reuse memory where practical; release manually allocated memory in languages that require it."
        )

    elif dynamic_memory:

        deduct(
            3,
            "Dynamic-memory indicator detected.",
            "Check that allocation is necessary and memory is released or managed appropriately."
        )


    if line_count > 250:

        deduct(
            5,
            "Large source file detected.",
            "Consider separating repeated logic into small functions to improve maintainability."
        )


    if conditionals >= 20:

        deduct(
            5,
            "Many conditional branches detected.",
            "Review whether repeated conditions can be simplified without changing behavior."
        )


    score = max(
        0,
        min(100, score)
    )


    efficiency = (
        "Good"
        if score >= 80
        else "Moderate"
        if score >= 60
        else "Needs review"
    )


    if not suggestions:

        suggestions.append(
            "No high-signal patterns were flagged. "
            "This heuristic scan is not a benchmark; "
            "compare runtime and memory for representative inputs."
        )


    # -----------------------------------------------------
    # ANALYSIS RESPONSE
    # -----------------------------------------------------

    return {

        "score": score,

        "efficiency": efficiency,

        "complexity": complexity,

        "lines": line_count,

        "characters": character_count,

        "loops": loops,

        "nested_loops": nested_loops,

        "recursion_count": recursion_count,

        "conditionals": conditionals,

        "functions": function_count,

        "output_operations": output_operations,

        "dynamic_memory": dynamic_memory,

        "issues": issues,

        "suggestions": suggestions,

        "score_breakdown": deductions,

        "language": language,

        "analysis_note": (
            "Static heuristic only. Score is not a direct "
            "measurement of energy use, carbon emissions, "
            "or actual algorithmic complexity."
        )

    }


# =========================================================
# INTERACTIVE TERMINAL - LOCAL MODE ONLY
# =========================================================

@app.websocket("/ws/run")
async def interactive_run(websocket: WebSocket):

    # Reject public interactive execution.
    if IS_PRODUCTION:

        await websocket.accept()

        await websocket.send_json({
            "type": "error",
            "text": "Interactive execution is disabled on the public demo."
        })

        await websocket.close()
        return


    await websocket.accept()

    temp_dir = tempfile.mkdtemp(
        prefix="ecocode-interactive-"
    )

    process = None
    master_fd = None

    start_time = time.perf_counter()
    peak_memory_mb = 0.0

    try:

        payload = await websocket.receive_json()

        code = payload.get("code", "")
        language = payload.get("language", "")
        initial_input = payload.get("input", "")


        supported_languages = [
            "C",
            "C++",
            "Python",
            "Java",
            "JavaScript"
        ]

        if language not in supported_languages:

            await websocket.send_json({
                "type": "error",
                "text": "Unsupported language."
            })

            return


        source_name = {
            "C": "main.c",
            "C++": "main.cpp",
            "Python": "main.py",
            "Java": "Main.java",
            "JavaScript": "main.js"
        }[language]


        source_path = os.path.join(
            temp_dir,
            source_name
        )


        with open(
            source_path,
            "w",
            encoding="utf-8"
        ) as file:

            file.write(code)


        # -------------------------------------------------
        # COMPILATION / COMMAND
        # -------------------------------------------------

        compiled = None

        if language == "C":

            compiled = subprocess.run(
                [
                    "gcc",
                    source_path,
                    "-o",
                    os.path.join(temp_dir, "main")
                ],
                capture_output=True,
                text=True,
                timeout=10
            )

            command = (
                [os.path.join(temp_dir, "main")]
                if compiled.returncode == 0
                else None
            )


        elif language == "C++":

            compiled = subprocess.run(
                [
                    "g++",
                    "-std=c++17",
                    source_path,
                    "-o",
                    os.path.join(temp_dir, "main")
                ],
                capture_output=True,
                text=True,
                timeout=10
            )

            command = (
                [os.path.join(temp_dir, "main")]
                if compiled.returncode == 0
                else None
            )


        elif language == "Python":

            command = [
                "python3",
                "-u",
                source_path
            ]


        elif language == "JavaScript":

            command = [
                "node",
                source_path
            ]


        else:

            compiled = subprocess.run(
                [
                    "javac",
                    source_path
                ],
                capture_output=True,
                text=True,
                timeout=10
            )

            command = (
                [
                    "java",
                    "-cp",
                    temp_dir,
                    "Main"
                ]
                if compiled.returncode == 0
                else None
            )


        if compiled is not None and compiled.returncode != 0:

            await websocket.send_json({
                "type": "compile_error",
                "text": compiled.stderr or compiled.stdout
            })

            return


        # -------------------------------------------------
        # START PTY
        # -------------------------------------------------

        await websocket.send_json({
            "type": "status",
            "text": "Running — terminal is ready. Type input below if your program asks for it."
        })


        master_fd, slave_fd = pty.openpty()


        process = subprocess.Popen(
            command,
            stdin=slave_fd,
            stdout=slave_fd,
            stderr=slave_fd,
            cwd=temp_dir,
            start_new_session=True,
            close_fds=True
        )


        os.close(slave_fd)
        slave_fd = None


        with process_lock:

            active_processes[
                f"ws-{id(process)}"
            ] = process


        if initial_input:

            os.write(
                master_fd,
                initial_input.encode(
                    "utf-8",
                    errors="replace"
                )
            )

            if not initial_input.endswith("\n"):

                os.write(
                    master_fd,
                    b"\n"
                )


        # -------------------------------------------------
        # TERMINAL OUTPUT READER
        # -------------------------------------------------

        async def read_terminal():

            nonlocal peak_memory_mb

            while process.poll() is None:

                ready, _, _ = await asyncio.to_thread(
                    select.select,
                    [master_fd],
                    [],
                    [],
                    0.15
                )


                if ready:

                    try:

                        data = os.read(
                            master_fd,
                            4096
                        )

                    except OSError:

                        break


                    if not data:
                        break


                    await websocket.send_json({
                        "type": "output",
                        "text": data.decode(
                            "utf-8",
                            errors="replace"
                        )
                    })


                # Memory estimate
                try:

                    psout = subprocess.check_output(
                        [
                            "ps",
                            "-o",
                            "rss=",
                            "-p",
                            str(process.pid)
                        ],
                        text=True
                    ).strip()


                    if psout:

                        peak_memory_mb = max(
                            peak_memory_mb,
                            float(psout) / 1024
                        )

                except Exception:
                    pass


                # 15-second execution limit
                if time.perf_counter() - start_time > 15:

                    try:
                        os.killpg(
                            process.pid,
                            signal.SIGKILL
                        )

                    except ProcessLookupError:
                        pass


                    await websocket.send_json({
                        "type": "timeout",
                        "text": "Program exceeded the 15 second execution limit."
                    })

                    return


            # Read remaining output
            try:

                while True:

                    ready, _, _ = await asyncio.to_thread(
                        select.select,
                        [master_fd],
                        [],
                        [],
                        0.05
                    )


                    if not ready:
                        break


                    data = os.read(
                        master_fd,
                        4096
                    )


                    if not data:
                        break


                    await websocket.send_json({
                        "type": "output",
                        "text": data.decode(
                            "utf-8",
                            errors="replace"
                        )
                    })


            except OSError:
                pass


        reader_task = asyncio.create_task(
            read_terminal()
        )


        # -------------------------------------------------
        # RECEIVE INPUT / STOP
        # -------------------------------------------------

        while (
            process.poll() is None
            and not reader_task.done()
        ):

            try:

                message = await asyncio.wait_for(
                    websocket.receive_json(),
                    timeout=0.2
                )


                if message.get("type") == "input":

                    text_in = message.get(
                        "text",
                        ""
                    )

                    os.write(
                        master_fd,
                        (
                            text_in + "\n"
                        ).encode(
                            "utf-8",
                            errors="replace"
                        )
                    )


                elif message.get("type") == "stop":

                    try:

                        os.killpg(
                            process.pid,
                            signal.SIGKILL
                        )

                    except ProcessLookupError:
                        pass

                    break


            except asyncio.TimeoutError:
                pass


            except WebSocketDisconnect:

                try:

                    os.killpg(
                        process.pid,
                        signal.SIGKILL
                    )

                except ProcessLookupError:
                    pass

                break


        await reader_task


        if process.poll() is None:

            try:

                process.wait(
                    timeout=1
                )

            except subprocess.TimeoutExpired:

                try:

                    os.killpg(
                        process.pid,
                        signal.SIGKILL
                    )

                except ProcessLookupError:
                    pass

                process.wait()


        status = (
            "success"
            if process.returncode == 0
            else "runtime_error"
        )


        await websocket.send_json({
            "type": "done",
            "status": status,
            "execution_time": round(
                time.perf_counter() - start_time,
                4
            ),
            "memory_used": round(
                peak_memory_mb,
                2
            ),
            "returncode": process.returncode
        })


    except subprocess.TimeoutExpired:

        await websocket.send_json({
            "type": "compile_error",
            "text": "Compilation exceeded the 10 second limit."
        })


    except WebSocketDisconnect:
        pass


    except Exception as exc:

        try:

            await websocket.send_json({
                "type": "error",
                "text": str(exc)
            })

        except Exception:
            pass


    finally:

        if process is not None:

            with process_lock:

                active_processes.pop(
                    f"ws-{id(process)}",
                    None
                )


            if process.poll() is None:

                try:

                    os.killpg(
                        process.pid,
                        signal.SIGKILL
                    )

                except ProcessLookupError:
                    pass


        if master_fd is not None:

            try:
                os.close(master_fd)

            except OSError:
                pass


        shutil.rmtree(
            temp_dir,
            ignore_errors=True
        )


        try:
            await websocket.close()

        except Exception:
            pass
