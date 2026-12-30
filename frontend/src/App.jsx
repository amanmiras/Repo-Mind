import { useState } from "react";

function lineClass(line) {
  if (line.startsWith("+") && !line.startsWith("+++")) return "added";
  if (line.startsWith("-") && !line.startsWith("---")) return "removed";
  return "";
}

export default function App() {
  const [repoPath, setRepoPath] = useState("sample_project");
  const [task, setTask] = useState("");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [backup, setBackup] = useState("");

  async function applyFix() {
    setLoading(true);
    setError("");
    try {
      const response = await fetch("/apply", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ run_id: result.run_id }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Request failed.");
      setBackup(data.backup_path);
    } catch (problem) {
      setError(`Could not apply the fix: ${problem.message}`);
    }
    setLoading(false);
  }

  async function runRepair() {
    setLoading(true);
    setError("");
    setResult(null);
    setBackup("");
    try {
      const response = await fetch("/repair", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ repo_path: repoPath, task }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Request failed.");
      setResult(data);
    } catch (problem) {
      setError(`Could not complete the request: ${problem.message}`);
    }
    setLoading(false);
  }

  return (
    <main>
      <h1>RepoMind</h1>

      <label>
        Project path
        <input value={repoPath} onChange={(e) => setRepoPath(e.target.value)} />
      </label>

      <label>
        What should be changed?
        <textarea
          rows="3"
          value={task}
          placeholder="Fix the bug in the discount calculation"
          onChange={(e) => setTask(e.target.value)}
        />
      </label>

      <button onClick={runRepair} disabled={loading || !repoPath.trim() || !task.trim()}>
        {loading ? "Working..." : "Run"}
      </button>

      {error && !result && <p className="fail">{error}</p>}

      {result && !result.success && (
        <section>
          <h2 className="fail">No passing fix found</h2>
          <pre>{result.log.join("\n")}</pre>
          <p>Your original files were not changed.</p>
        </section>
      )}

      {result && result.success && (
        <section>
          <h2>What was wrong</h2>
          <p>{result.explanation}</p>

          <h2>Changes</h2>
          <pre>
            {result.diff.split("\n")
              .filter((line) => !line.startsWith("@@"))
              .map((line, index) => (
                <div key={index} className={lineClass(line)}>{line || " "}</div>
              ))}
          </pre>

          <h2>Test result</h2>
          <p className="pass">{result.summary}</p>
          <p>Corrected copy: <code>{result.copy_path}</code></p>

          {backup ? (
            <p className="pass">Applied to your project. Backup saved in: <code>{backup}</code></p>
          ) : (
            <>
              <p>Your original files have not been changed yet.</p>
              <button onClick={applyFix} disabled={loading}>Apply to my project</button>
              {error && <p className="fail">{error}</p>}
            </>
          )}
        </section>
      )}
    </main>
  );
}
