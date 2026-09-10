const { execSync } = require('child_process');

const port = process.argv[2] || 5173;

function killPort(p) {
  try {
    if (process.platform === 'win32') {
      const output = execSync(`netstat -ano`, { encoding: 'utf8' });
      const lines = output.trim().split('\n');
      const pids = new Set();
      const regex = new RegExp(`:${p}\\s+.*LISTENING\\s+(\\d+)`, 'i');

      for (const line of lines) {
        const match = line.match(regex);
        if (match && match[1] && match[1] !== '0') {
          pids.add(match[1].trim());
        }
      }

      for (const pid of pids) {
        try {
          console.log(`[kill-port] Terminating existing process on port ${p} (PID: ${pid})...`);
          execSync(`taskkill /F /PID ${pid}`, { stdio: 'ignore' });
        } catch {
          // ignore if process already exited
        }
      }
      if (pids.size > 0) {
        console.log(`[kill-port] Port ${p} released.`);
      }
    } else {
      execSync(`lsof -ti:${p} | xargs kill -9 2>/dev/null || true`, { stdio: 'ignore' });
    }
  } catch {
    // No process found or already exited
  }
}

killPort(port);

