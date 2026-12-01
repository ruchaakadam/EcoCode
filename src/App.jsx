import { useState, useRef } from "react";

import {
  Leaf,
  Sun,
  Moon,
  ChevronDown,
  Plus,
  X,
  Maximize2,
  FileText,
  Trash2,
  Copy,
  Play,
  Square,
  Download,
  SlidersHorizontal,
  Clock,
  Check,
  Lightbulb,
  Globe,
} from "lucide-react";

import "./App.css";


function App() {

  // =========================================
  // LANGUAGE
  // =========================================

  const [language, setLanguage] = useState("C++");


  // =========================================
  // CODE
  // =========================================

  const [code, setCode] = useState(`#include <iostream>
using namespace std;

int main() {

    int a, b;

    cin >> a >> b;

    cout << "Sum = " << a + b;

    return 0;
}`);


  // =========================================
  // INPUT
  // =========================================

  const [input, setInput] = useState("");


  // =========================================
  // OUTPUT
  // =========================================

  const [output, setOutput] = useState(
    "Enter input and press Run."
  );


  // =========================================
  // RUNNING STATE
  // =========================================

  const [isRunning, setIsRunning] = useState(false);
  const [darkMode, setDarkMode] = useState(true);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const runController = useRef(null);
  const terminalSocket = useRef(null);
  const [terminalInput, setTerminalInput] = useState("");
  const runIdRef = useRef(null);


  // =========================================
  // EXECUTION STATUS
  // =========================================

  const [executionStatus, setExecutionStatus] =
  useState("Ready");

const [executionTime, setExecutionTime] =
  useState(null);

const [memoryUsed, setMemoryUsed] =
  useState(null);
  // =========================================
  // ANALYSIS
  // =========================================

  const [analysis, setAnalysis] = useState({

    score: 86,

    efficiency: "Ready",

    complexity: "Not analyzed",

    lines: 0,

    loops: 0,

    nested_loops: 0,

    recursion_count: 0,

    conditionals: 0,

    functions: 0,

    output_operations: 0,

    dynamic_memory: 0,

    issues: [],

    suggestions: [],

  });


  // =========================================
  // LANGUAGES
  // =========================================

  const languages = [

    {
      name: "C",
      icon: "C",
    },

    {
      name: "C++",
      icon: "C++",
    },

    {
      name: "Python",
      icon: "🐍",
    },

    {
      name: "Java",
      icon: "☕",
    },

    {
      name: "JavaScript",
      icon: "JS",
    },

  ];


  // =========================================
  // ANALYZE CODE
  // =========================================

  const analyzeCode = async () => {

    try {

      const response = await fetch(
        "https://ecocode-backend-03jn.onrender.com/analyze",
        {
          method: "POST",

          headers: {
            "Content-Type": "application/json",
          },

          body: JSON.stringify({
            code: code,
            language: language,
          }),
        }
      );


      if (!response.ok) {

        throw new Error(
          `Analysis failed: ${response.status}`
        );

      }


      const result = await response.json();
      setExecutionTime(
  result.execution_time ?? null
);

setMemoryUsed(
  result.memory_used ?? null
);
      setExecutionTime(
  result.execution_time ?? null
);

setMemoryUsed(
  result.memory_used ?? null
);

      setAnalysis(result);

    }

    catch (error) {

      console.error(error);


      setAnalysis({

        score: 0,

        efficiency: "Error",

        complexity: "Unavailable",

        lines: 0,

        loops: 0,

        nested_loops: 0,

        recursion_count: 0,

        conditionals: 0,

        functions: 0,

        output_operations: 0,

        dynamic_memory: 0,

        issues: [
          "Could not connect to analysis server."
        ],

        suggestions: [
          "Make sure the FastAPI backend is running."
        ],

      });

    }

  };


  // =========================================
  // RUN CODE
  // =========================================
const runCode = async () => {
  setIsRunning(true);
  setExecutionStatus("Starting...");
  setExecutionTime(null);
  setMemoryUsed(null);
  setOutput("");
  setTerminalInput("");
  const backendHost =
    window.location.hostname === "localhost" ||
    window.location.hostname === "127.0.0.1"
      ? "127.0.0.1:8000"
      : "ecocode-backend-03jn.onrender.com";

  const protocol = window.location.protocol === "https:" ? "wss" : "ws";

const socket = new WebSocket(`${protocol}://${backendHost}/ws/run`);  terminalSocket.current = socket;
  socket.onopen = () => {
    socket.send(JSON.stringify({ code, language, input }));
  };
  socket.onmessage = (event) => {
    const data = JSON.parse(event.data);
    if (data.type === "output") setOutput((previous) => previous + data.text);
    else if (data.type === "status") setExecutionStatus("Running");
    else if (data.type === "compile_error") {
      setOutput((previous) => previous + `\nCompilation Error:\n${data.text}`);
      setExecutionStatus("Compilation Error");
      setIsRunning(false);
    } else if (data.type === "timeout") {
      setOutput((previous) => previous + `\n${data.text}`);
      setExecutionStatus("Timeout");
      setIsRunning(false);
    } else if (data.type === "error") {
      setOutput((previous) => previous + `\nError: ${data.text}`);
      setExecutionStatus("Error");
      setIsRunning(false);
    } else if (data.type === "done") {
      setExecutionTime(data.execution_time ?? null);
      setMemoryUsed(data.memory_used ?? null);
      setExecutionStatus(data.status === "success" ? "Success" : "Runtime Error");
      setIsRunning(false);
      terminalSocket.current = null;
    }
  };
  socket.onerror = () => {
    setOutput((previous) => previous + "\nCould not connect to interactive compiler backend.");
    setExecutionStatus("Backend Error");
    setIsRunning(false);
  };
  socket.onclose = () => {
    if (terminalSocket.current === socket && isRunning) setIsRunning(false);
  };
};

const sendTerminalInput = () => {
  const socket = terminalSocket.current;
  if (socket && socket.readyState === WebSocket.OPEN && terminalInput.length > 0) {
    socket.send(JSON.stringify({ type: "input", text: terminalInput }));
    setTerminalInput("");
  }
};

const stopCode = async () => {
  if (terminalSocket.current && terminalSocket.current.readyState === WebSocket.OPEN) {
    terminalSocket.current.send(JSON.stringify({ type: "stop" }));
    terminalSocket.current.close();
    terminalSocket.current = null;
  }
  setIsRunning(false);
  setExecutionStatus("Stopped");
  setOutput((previous) => previous + "\nExecution stopped by user.");
};

const formatCode = () => {
  // Keep Python's indentation intact; normalize trailing whitespace and blank lines.
  if (language === "Python") {
    const formatted = code
      .split("\n")
      .map((line) => line.replace(/[\t ]+$/g, ""))
      .join("\n")
      .replace(/\n{3,}/g, "\n\n");
    setCode(formatted.trimEnd() + (formatted.trim() ? "\n" : ""));
    return;
  }

  // Lightweight indentation formatter for brace-based languages.
  const lines = code.split("\n");
  let indent = 0;
  const formatted = lines.map((rawLine) => {
    const line = rawLine.trim();
    if (!line) return "";
    if (line.startsWith("}")) indent = Math.max(0, indent - 1);
    const result = "    ".repeat(indent) + line;
    const opens = (line.match(/\{/g) || []).length;
    const closes = (line.match(/\}/g) || []).length;
    indent = Math.max(0, indent + opens - closes);
    return result;
  }).join("\n");
  setCode(formatted.trimEnd() + (formatted.trim() ? "\n" : ""));
};

const toggleFullscreen = () => setIsFullscreen((previous) => !previous);
  // =========================================
  // CLEAR CODE
  // =========================================

  const clearCode = () => {

    setCode("");

    setOutput("");

    setExecutionStatus("Ready");
setExecutionTime(null);
setMemoryUsed(null);
    setAnalysis({

      score: 0,

      efficiency: "Ready",

      complexity: "Not analyzed",

      lines: 0,

      loops: 0,

      nested_loops: 0,

      recursion_count: 0,

      conditionals: 0,

      functions: 0,

      output_operations: 0,

      dynamic_memory: 0,

      issues: [],

      suggestions: [],

    });

  };


  // =========================================
  // CLEAR INPUT
  // =========================================

  const clearInput = () => {

    setInput("");

  };


  // =========================================
  // COPY OUTPUT
  // =========================================

  const copyOutput = async () => {

    try {

      await navigator.clipboard.writeText(
        output
      );

    }

    catch (error) {

      console.error(
        "Could not copy output:",
        error
      );

    }

  };


  // =========================================
  // DOWNLOAD CODE
  // =========================================

  const downloadCode = () => {

    let extension = "txt";


    if (language === "C++") {

      extension = "cpp";

    }

    else if (language === "C") {

      extension = "c";

    }

    else if (language === "Python") {

      extension = "py";

    }

    else if (language === "Java") {

      extension = "java";

    }

    else if (language === "JavaScript") {

      extension = "js";

    }


    const blob = new Blob(
      [code],
      {
        type: "text/plain",
      }
    );


    const url =
      URL.createObjectURL(blob);


    const link =
      document.createElement("a");


    link.href = url;

    link.download =
      `main.${extension}`;


    document.body.appendChild(link);

    link.click();

    document.body.removeChild(link);


    URL.revokeObjectURL(url);

  };


  // =========================================
  // LANGUAGE CHANGE
  // =========================================

  const changeLanguage = (languageName) => {

    setLanguage(languageName);


    if (languageName === "C++") {

      setCode(`#include <iostream>
using namespace std;

int main() {

    int a, b;

    cin >> a >> b;

    cout << "Sum = " << a + b;

    return 0;
}`);

    }


    else if (languageName === "C") {

      setCode(`#include <stdio.h>

int main() {

    int a, b;

    scanf("%d %d", &a, &b);

    printf("Sum = %d", a + b);

    return 0;
}`);

    }


    else if (languageName === "Python") {

      setCode(`a, b = map(int, input().split())

print("Sum =", a + b)`);

    }


    else if (languageName === "Java") {

      setCode(`import java.util.Scanner;

public class Main {

    public static void main(String[] args) {

        Scanner sc = new Scanner(System.in);

        int a = sc.nextInt();
        int b = sc.nextInt();

        System.out.println("Sum = " + (a + b));

    }
}`);

    }


    else if (languageName === "JavaScript") {

      setCode(`const fs = require("fs");

const input = fs.readFileSync(
    0,
    "utf8"
).trim().split(/\\s+/).map(Number);

const a = input[0];
const b = input[1];

console.log("Sum =", a + b);`);

    }


    // Reset analysis after changing language

    setAnalysis({

      score: 86,

      efficiency: "Ready",

      complexity: "Not analyzed",

      lines: 0,

      loops: 0,

      nested_loops: 0,

      recursion_count: 0,

      conditionals: 0,

      functions: 0,

      output_operations: 0,

      dynamic_memory: 0,

      issues: [],

      suggestions: [],

    });

  };


  // =========================================
  // KEYBOARD SHORTCUT
  // =========================================

  const handleEditorKeyDown = (event) => {

    if (
      (event.metaKey || event.ctrlKey) &&
      event.key === "Enter"
    ) {

      event.preventDefault();

      runCode();

    }

  };


  // =========================================
  // UI
  // =========================================

  return (

    <div className={`app ${darkMode ? "dark-mode" : "light-mode"} ${isFullscreen ? "editor-fullscreen" : ""}`}>


      {/* =====================================
          NAVBAR
      ====================================== */}

      <header className="navbar">

        <div className="brand">

          <div className="brand-icon">

            <Leaf size={40} />

          </div>


          <div>

            <div className="brand-name">

              Eco<span>Code</span>

            </div>


            <div className="tagline">

              Code. Execute. Analyze.
              For a Greener Tomorrow.

            </div>

          </div>

        </div>


        <nav>

          <a href="#">
            Home
          </a>


          <a
            href="#"
            className="active"
          >
            Compiler
          </a>


          <a href="#">
            Features
          </a>


          <a href="#">
            About
          </a>

        </nav>


        <div className="nav-right">

          <button className="icon-button" onClick={() => setDarkMode((prev) => !prev)} title={darkMode ? "Switch to light mode" : "Switch to dark mode"}>
            {darkMode ? <Sun size={22} /> : <Moon size={22} />}
          </button>


          <div className="profile">
  <div className="avatar">
    R
  </div>

  <span>
    Rucha
  </span>

  <ChevronDown size={17} />
</div>


          <div className="impact-text">

            <i>
              Small Code
            </i>

            <br />

            <i>
              Big Impact!
            </i>


            <Leaf size={18} />

          </div>

        </div>

      </header>



      {/* =====================================
          MAIN
      ====================================== */}

      <main className="main-layout">


        {/* ===================================
            LEFT SIDEBAR
        ==================================== */}

        <aside className="sidebar">


          {/* LANGUAGE */}

          <section className="side-card">

            <h3>
              Select Language
            </h3>


            <div className="language-list">

              {languages.map(
                (lang) => (

                  <button
                    key={lang.name}

                    className={
                      `language ${
                        language === lang.name
                          ? "selected"
                          : ""
                      }`
                    }

                    onClick={() =>
                      changeLanguage(
                        lang.name
                      )
                    }

                  >

                    <div
                      className={
                        `language-icon ${
                          lang.name === "C++"
                            ? "cpp"
                            : lang.name === "C"
                            ? "c"
                            : lang.name ===
                              "JavaScript"
                            ? "javascript"
                            : ""
                        }`
                      }
                    >

                      {lang.icon}

                    </div>


                    <span>
                      {lang.name}
                    </span>

                  </button>

                )
              )}

            </div>

          </section>



          {/* OPTIONS */}

          <section className="side-card options">

            <h3>
              Options
            </h3>


            <button onClick={() => setDarkMode((prev) => !prev)}>
              {darkMode ? <Sun size={21} /> : <Moon size={21} />}
              {darkMode ? "Light Mode" : "Dark Mode"}
            </button>


            <button onClick={formatCode}>
              <SlidersHorizontal size={21} />
              Format Code
            </button>


            <button
              onClick={clearCode}
            >

              <Trash2 size={21} />

              Clear Editor

            </button>


            <button
              onClick={downloadCode}
            >

              <Download size={21} />

              Download Code

            </button>

          </section>



          {/* QUOTE */}

          <section className="quote-card">

            <Leaf size={27} />


            <p>

              “Better
              <br />
              Code.
              <br />
              A Cleaner
              <br />
              Planet.”

            </p>


            <div className="decor-leaves">

              <Leaf size={35} />

              <Leaf size={25} />

            </div>

          </section>

        </aside>



        {/* ===================================
            EDITOR
        ==================================== */}

        <section className="editor-section">


          {/* TAB BAR */}

          <div className="editor-tab-bar">

            <div className="editor-tab">

              <FileText size={17} />

              <span>
                main.
                {language === "C++"
                  ? "cpp"
                  : language === "C"
                  ? "c"
                  : language === "Python"
                  ? "py"
                  : language === "Java"
                  ? "java"
                  : "js"}
              </span>

              <X size={18} />

            </div>


            <button className="new-tab">

              <Plus size={23} />

            </button>


            <button className="fullscreen" onClick={toggleFullscreen} title={isFullscreen ? "Exit fullscreen" : "Fullscreen editor"}>
              {isFullscreen ? <X size={19} /> : <Maximize2 size={19} />}
            </button>

          </div>



          {/* CODE EDITOR */}

          <div className="code-editor">


            <div className="line-numbers">

              {code
                .split("\n")
                .map(
                  (_, index) => (

                    <div
                      key={index}
                    >

                      {index + 1}

                    </div>

                  )
                )}

            </div>


            <textarea

              value={code}

              onChange={(event) =>
                setCode(
                  event.target.value
                )
              }

              onKeyDown={
                handleEditorKeyDown
              }

              spellCheck="false"

            />

          </div>



          {/* ACTION BUTTONS */}

          <div className="editor-actions">


            <button

              className="run-button"

              onClick={runCode}

              disabled={isRunning}

            >

              <Play
                size={20}
                fill="currentColor"
              />


              {isRunning
                ? "Running..."
                : "Run"}


              <span className="shortcut">
                ⌘ + Enter
              </span>

            </button>


            <button className="action-button" onClick={stopCode} disabled={!isRunning}>
              <Square size={18} fill="currentColor" />
              Stop
            </button>


            <button

              className="action-button analyze"

              onClick={analyzeCode}

            >

              <Leaf size={19} />

              Analyze

            </button>


            <button

              className="action-button"

              onClick={clearCode}

            >

              <Trash2 size={18} />

              Clear

            </button>

          </div>



          {/* BOTTOM MESSAGE */}

          <div className="bottom-message">

            <span>

              “Efficient code today.
              A sustainable tomorrow.”

            </span>


            <Globe size={42} />

          </div>

        </section>



        {/* ===================================
            RIGHT PANEL
        ==================================== */}

        <aside className="right-panel">


          {/* INPUT */}

          <section className="panel-card">

            <div className="panel-header">

              <div>

                <FileText size={20} />

                <h3>
                  Preloaded Input (optional)
                </h3>

              </div>


              <button
                onClick={clearInput}
              >

                <Trash2 size={16} />

                Clear

              </button>

            </div>


            <textarea

              className="input-area"

              value={input}

              onChange={(event) =>
                setInput(
                  event.target.value
                )
              }

            />

          </section>



          {/* OUTPUT */}

          <section className="panel-card">

            <div className="panel-header">

              <div>

                <div className="output-icon">

                  <Play
                    size={12}
                    fill="currentColor"
                  />

                </div>


                <h3>
                  Output
                </h3>

              </div>


              <button
                onClick={copyOutput}
              >

                <Copy size={16} />

                Copy

              </button>

            </div>


            <pre className="output-area">

              {output}

            </pre>

            <div className="interactive-terminal-input">
              <div className="terminal-hint">Interactive input — when your program waits for input, type here and press Enter / Send.</div>
              <div className="terminal-input-row">
                <input
                  value={terminalInput}
                  onChange={(event) => setTerminalInput(event.target.value)}
                  onKeyDown={(event) => { if (event.key === "Enter") sendTerminalInput(); }}
                  placeholder={isRunning ? "Type input for your program..." : "Run a program that requests input first"}
                  disabled={!isRunning}
                />
                <button onClick={sendTerminalInput} disabled={!isRunning || !terminalInput.length}>Send</button>
              </div>
            </div>

          </section>



          {/* EXECUTION DETAILS */}

          <section className="panel-card">

            <div className="panel-title">

              <Clock size={21} />

              <h3>
                Execution Details
              </h3>

            </div>


            <div className="execution-details">


              <div>

                <span>
                  Status:
                </span>


                <strong
                  className={
                    executionStatus ===
                    "Success"
                      ? "success"
                      : ""
                  }
                >

                  <span className="status-dot">
                  </span>

                  {executionStatus}

                </strong>

              </div>
              <div>
<div>

  <span>
    Execution Time:
  </span>

  <strong>
    {executionTime !== null
      ? `${executionTime} s`
      : "Run to measure"}
  </strong>

</div>


<div>

  <span>
    Memory Used:
  </span>

  <strong>
    {memoryUsed !== null
      ? `${memoryUsed} MB`
      : "Run to measure"}
  </strong>

</div>
                <span>
                  Language:
                </span>


                <strong>
                  {language}
                </strong>

              </div>

            </div>

          </section>



          {/* SUSTAINABILITY */}

          <section className="panel-card sustainability">


            <div className="panel-title">

              <Leaf size={22} />

              <h3>
                Code Analysis
                (Sustainability)
              </h3>

            </div>



            <div className="score-section">


              {/* SCORE */}

              <div className="score-circle">

                <div className="score-inner">

                  <strong>
                    {analysis.score}
                  </strong>

                  <span>
                    / 100
                  </span>

                </div>

              </div>



              {/* ANALYSIS LIST */}

              <div className="analysis-list">


                <div>

                  <Check size={18} />

                  {analysis.complexity}

                </div>


                <div>

                  <Check size={18} />

                  {analysis.lines}
                  {" "}
                  lines analyzed

                </div>


                <div>

                  <Check size={18} />

                  {analysis.loops}
                  {" "}
                  loop(s) detected

                </div>


                <div>

                  <Check size={18} />

                  {analysis.output_operations}
                  {" "}
                  output operation(s)

                </div>

                <div>
                  <Check size={18} />
                  {analysis.recursion_count ?? 0} recursive pattern(s)
                </div>

                <div>
                  <Check size={18} />
                  {analysis.conditionals ?? 0} conditional(s)
                </div>

                <div>
                  <Check size={18} />
                  {analysis.functions ?? 0} function(s) detected
                </div>

              </div>

            </div>



            {/* ISSUES */}

            {analysis.issues &&
              analysis.issues.length > 0 && (

                <div className="analysis-issues">

                  {analysis.issues.map(
                    (issue, index) => (

                      <div key={index}>

                        ⚠ {issue}

                      </div>

                    )
                  )}

                </div>

              )}



            {analysis.analysis_note && (
              <p className="analysis-note">{analysis.analysis_note}</p>
            )}

            {/* SUGGESTION */}

            <div className="suggestion">

              <div className="suggestion-title">

                <Lightbulb size={18} />

                Suggestion:

              </div>


              <p>

                {analysis.suggestions?.[0] ||
                  "Press Analyze to inspect your code."}

              </p>

            </div>


          </section>

        </aside>

      </main>

    </div>

  );

}


export default App;