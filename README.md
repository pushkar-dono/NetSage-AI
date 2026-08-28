# NetSage AI

A polished Streamlit prototype for the NetSage AI network troubleshooting project.

## Included
- 30 network troubleshooting cases
- Incident investigation workspace
- Deterministic rule-based validation
- AI-style diagnosis panel (offline/demo)
- Human approval / edit / reject workflow
- Audit log
- Overview dashboard
- No live network commands are executed

## Run on macOS
```bash
cd NetSage_AI_source_files
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

This opens the app in your browser. If Streamlit only prints the URL in Terminal, manually open:
http://localhost:8501

## Important
This is a demo application. It does not connect to Cisco Packet Tracer or a live network.
