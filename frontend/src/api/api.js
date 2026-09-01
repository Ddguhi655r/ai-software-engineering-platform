import axios from "axios";

// A hardcoded host means a deployed build asks the *visitor's* machine
// for the API, which fails for everyone but the developer. The default
// stays localhost so nothing changes when running locally.
const baseURL = import.meta.env.VITE_API_URL || "http://localhost:8000";

const api = axios.create({
    baseURL,
    headers: {
        "Content-Type": "application/json",
    },
    // Generating and verifying a project runs real installs and builds,
    // and starting one can take minutes on first run (npm install). The
    // default browser/axios timeout is far too short for that, and a
    // premature timeout looks identical to a crash to the user.
    // A rate-limited free provider pauses 15s between calls, so a
    // 60-file project spends several minutes waiting before any work
    // happens. A real run passed 15 minutes and the browser aborted a
    // generation the server was still performing - which looked to the
    // user like a failure over a run that was fine.
    timeout: 45 * 60 * 1000,
});

export default api;
