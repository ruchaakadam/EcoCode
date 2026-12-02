# 🌱 EcoCode — Green Code Analysis Platform

**Write Smarter. Code Greener. Build Sustainably.**

EcoCode is a sustainability-focused, multi-language code analysis platform designed to help developers identify potentially inefficient programming patterns and write more optimized code.

It analyzes source code, detects patterns such as loops, nested loops and recursion, and provides heuristic sustainability scores along with actionable optimization suggestions.

The goal of EcoCode is to encourage developers to think beyond functionality and consider the efficiency and potential resource impact of the code they write.

## 🚀 Live Demo

**Frontend:** https://eco-code-nu.vercel.app

## 💡 Problem Statement

Software development often focuses on functionality, performance and correctness, while the resource efficiency of code receives less attention.

I built EcoCode to explore how developers can become more conscious of potentially resource-intensive coding patterns through accessible code analysis and optimization recommendations.

## ✨ Features

### 1. Multi-Language Code Analysis
Supports five programming languages:
- Python
- C
- C++
- Java
- JavaScript

### 2. Code Pattern Detection
Identifies programming structures including:
- Loops and nested loops
- Recursive functions
- Conditional statements
- Function definitions
- Output operations

### 3. Sustainability Scoring
Generates a heuristic score based on detected code patterns and potential inefficiencies.

### 4. Optimization Suggestions
Provides recommendations to help developers identify and improve potentially inefficient code structures.

### 5. Complexity Pattern Identification
Highlights potential complexity patterns such as:
- O(n)
- O(n²)
- Recursive patterns

These are heuristic indicators, not formal complexity proofs.

### 6. Online Code Editor
Provides a browser-based interface where users can write code, select a programming language and analyze their source code.

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Frontend | React.js |
| Backend | Python, FastAPI |
| API Communication | REST API |
| Programming Languages Analyzed | Python, C, C++, Java, JavaScript |
| Frontend Deployment | Vercel |
| Backend Deployment | Render |
| Version Control | Git and GitHub |

## 🏗️ Project Architecture

The application follows a frontend-backend architecture.

1. The user writes code in the React-based editor.
2. The frontend sends the source code and selected language to the FastAPI backend.
3. The analysis engine examines the code and identifies programming patterns.
4. The backend calculates a heuristic sustainability score and generates suggestions.
5. The frontend displays the analysis results.

## 📂 Project Structure

```text
EcoCode/
│
├── backend/
│   ├── main.py
│   └── requirements.txt
│
├── src/
│   ├── App.jsx
│   ├── App.css
│   └── index.css
│
├── public/
├── package.json
├── index.html
└── README.md
```

*Additional files and directories may be present in the repository.*

## ⚙️ Running Locally

### Prerequisites
- Node.js and npm
- Python 3
- Git

### 1. Clone the repository

```bash
git clone https://github.com/ruchaakadam/EcoCode.git
cd EcoCode
```

### 2. Set up the backend

```bash
cd backend
python -m venv venv
```

Activate the environment:

**macOS/Linux:**
```bash
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the backend:

```bash
uvicorn main:app --reload --port 8000
```

### 3. Set up the frontend

Open another terminal:

```bash
cd EcoCode
npm install
npm run dev
```

Open the local development URL displayed by Vite.

## 🔐 Current Limitations

- Public code execution and interactive terminal access are currently disabled while secure sandboxing is being developed.
- Code analysis uses heuristic pattern detection and scoring.
- Sustainability scores are estimates based on code patterns, not direct measurements of electricity consumption or carbon emissions.
- Complexity pattern identification is indicative rather than a formal complexity analysis.

## 🔮 Future Enhancements

- Secure, isolated online code execution.
- Interactive input/output support.
- Execution-time and memory profiling.
- More advanced language-specific code analysis.
- Improved sustainability estimation.
- More detailed optimization recommendations.

## 🎯 Project Objective

EcoCode explores the intersection of software development and sustainable computing.

It aims to promote awareness of efficient programming practices and encourage developers to consider resource-conscious coding habits.

---

**Built with 🌱 to encourage greener software development.**