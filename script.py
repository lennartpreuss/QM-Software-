import streamlit as st
import streamlit.components.v1 as components
from openai import OpenAI
from openai import AuthenticationError as OpenAIAuthError
import json
import os
import tempfile
import urllib.request
from io import BytesIO
from pathlib import Path

def _load_api_key():
    """Load API key from (in order): env var, Streamlit secrets, .env file. Never expose in UI."""
    # 1. Environment variable (production: set in hosting platform)
    key = os.environ.get("OPENAI_API_KEY", "").strip()
    if key:
        return key
    # 2. Streamlit secrets (Streamlit Community Cloud)
    try:
        key = (st.secrets.get("OPENAI_API_KEY") or "").strip()
        if key:
            return key
    except (AttributeError, FileNotFoundError):
        pass
    # 3. Local .env file (development only)
    env_path = Path(__file__).parent / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                if k.strip().upper() == "OPENAI_API_KEY":
                    return v.strip().strip('"').strip("'")
    return ""

# Page setup
st.set_page_config(page_title="VDA 6.3 8D Configurator", layout="wide", initial_sidebar_state="expanded")

# Business Design - Custom CSS
st.markdown("""
<style>
    /* Corporate color palette */
    :root {
        --primary: #1e3a5f;
        --secondary: #2c5282;
        --accent: #3182ce;
        --bg-dark: #0f172a;
        --bg-card: #1e293b;
        --text: #334155;
        --border: #e2e8f0;
    }
    
    /* Header Banner */
    .main-header {
        background: linear-gradient(135deg, #1e3a5f 0%, #2c5282 100%);
        padding: 1.5rem 2rem;
        margin: -1rem -1rem 2rem -1rem;
        border-radius: 0;
        color: white;
        box-shadow: 0 2px 8px rgba(30, 58, 95, 0.2);
    }
    .main-header h1 {
        font-size: 1.6rem;
        font-weight: 600;
        margin: 0;
        letter-spacing: -0.02em;
    }
    .main-header p {
        font-size: 0.9rem;
        opacity: 0.9;
        margin: 0.35rem 0 0 0;
    }
    
    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background: #f8fafc;
        border-right: 1px solid #e2e8f0;
    }
    [data-testid="stSidebar"] .stMarkdown {
        font-weight: 500;
    }
    
    /* Section headers */
    .section-title {
        font-size: 0.75rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #64748b;
        margin-bottom: 0.5rem;
        border-bottom: 1px solid #e2e8f0;
        padding-bottom: 0.5rem;
    }
    
    /* Cards/Containers */
    .stTextArea textarea {
        border: 1px solid #e2e8f0;
        border-radius: 6px;
    }
    
    /* Report output styling */
    div[data-testid="stVerticalBlock"] > div {
        padding: 0.5rem 0;
    }
</style>
""", unsafe_allow_html=True)

# Business Header
st.markdown("""
<div class="main-header">
    <h1>8D-Report Generator</h1>
    <p>VDA 6.3 · Quality Management · From bullet points to professional report</p>
</div>
""", unsafe_allow_html=True)

# API Key: from env / secrets / .env only (never exposed in UI for security)
api_key = _load_api_key()
with st.sidebar:
    st.markdown("**Report Metadata**")
    report_nr = st.text_input("Report No.", placeholder="8D-2024-001", key="report_nr")
    part_nr = st.text_input("Part No. / Part Number", placeholder="12345-ABC", key="part_nr")
    customer = st.text_input("Customer", placeholder="Customer name", key="customer")
    team_lead = st.text_input("8D Team Lead", placeholder="Name of team leader", key="team_lead")
    date_opened = st.date_input("Date Opened", key="date_opened")
    date_closed = st.date_input("Date Closed", key="date_closed")
    st.markdown("---")
    if api_key:
        st.success("API configured")
        st.caption("Key from environment / secrets")
    else:
        st.error("API key not configured")
        st.caption("Set OPENAI_API_KEY in environment or Streamlit secrets. See README.")
    st.markdown("---")
    st.caption("Inputs are sent to OpenAI (USA) for AI generation. Not stored on server.")

if not api_key:
    st.error(
        "**OpenAI API key required.** Configure it in your deployment:\n\n"
        "- **Streamlit Community Cloud:** App settings → Secrets → add `OPENAI_API_KEY`\n"
        "- **Docker/Server:** Set the `OPENAI_API_KEY` environment variable\n"
        "- **Local development:** Create a `.env` file with `OPENAI_API_KEY=sk-...`"
    )
else:
    client = OpenAI(api_key=api_key)

    # Input area
    col1, col2 = st.columns(2)

    with col1:
        st.markdown('<p class="section-title">Input · Bullet Points</p>', unsafe_allow_html=True)
        r1, r2 = st.columns([3, 1])
        with r1:
            st.markdown("**D1 - Form Team**")
        with r2:
            d1_date = st.date_input("D1", key="d1_date", label_visibility="collapsed")
        d1 = st.text_area("D1_input", placeholder="e.g. QA, Production, Purchasing, Supplier", label_visibility="collapsed", key="d1_ta")
        with st.expander("**D2 - Describe Problem (5W2H)**", expanded=True):
            r1, r2 = st.columns([3, 1])
            with r1: st.markdown("**Who** – affected party")
            with r2: d2_date = st.date_input("D2", key="d2_date", label_visibility="collapsed")
            d2_who = st.text_input("D2_Who", placeholder="e.g. Customer X, Production line 3", label_visibility="collapsed", key="d2_who")
            d2_what = st.text_input("D2_What", placeholder="What is the defect/problem?", label_visibility="collapsed", key="d2_what")
            d2_where = st.text_input("D2_Where", placeholder="Where did it occur?", label_visibility="collapsed", key="d2_where")
            d2_when = st.text_input("D2_When", placeholder="When was it discovered?", label_visibility="collapsed", key="d2_when")
            d2_why = st.text_input("D2_Why", placeholder="Why is it a problem?", label_visibility="collapsed", key="d2_why")
            d2_how = st.text_input("D2_How", placeholder="How was it detected?", label_visibility="collapsed", key="d2_how")
            d2_how_many = st.text_input("D2_HowMany", placeholder="How many parts / how much affected?", label_visibility="collapsed", key="d2_howmany")
        r1, r2 = st.columns([3, 1])
        with r1:
            st.markdown("**D3 - Immediate Actions**")
        with r2:
            d3_date = st.date_input("D3", key="d3_date", label_visibility="collapsed")
        d3 = st.text_area("D3_input", placeholder="e.g. Batch blocked, 100% inspection", label_visibility="collapsed", key="d3_ta")

        # D4 - Root Cause (4 categories, each with own date + verified)
        with st.expander("**D4 - Root Cause**", expanded=True):
            r1, r2, r3 = st.columns([2, 1, 1])
            with r1: st.markdown("**Cause Occurrence · technical**")
            with r2: d4_occ_tech_date = st.date_input("D4_occ_tech", key="d4_occ_tech_date", label_visibility="collapsed")
            with r3: d4_occ_tech_verified = st.checkbox("Verified", key="d4_occ_tech_verified")
            d4_auftr_tech = st.text_area("D4_occ_tech_ta", placeholder="e.g. Loose sensor, tool wear", label_visibility="collapsed", key="d4_at")
            r1, r2, r3 = st.columns([2, 1, 1])
            with r1: st.markdown("**Cause Occurrence · systematic**")
            with r2: d4_occ_sys_date = st.date_input("D4_occ_sys", key="d4_occ_sys_date", label_visibility="collapsed")
            with r3: d4_occ_sys_verified = st.checkbox("Verified", key="d4_occ_sys_verified")
            d4_auftr_sys = st.text_area("D4_occ_sys_ta", placeholder="e.g. Missing inspection planning, FMEA gap", label_visibility="collapsed", key="d4_as")
            r1, r2, r3 = st.columns([2, 1, 1])
            with r1: st.markdown("**Cause Non-Detection · technical**")
            with r2: d4_non_tech_date = st.date_input("D4_non_tech", key="d4_non_tech_date", label_visibility="collapsed")
            with r3: d4_non_tech_verified = st.checkbox("Verified", key="d4_non_tech_verified")
            d4_nicht_tech = st.text_area("D4_non_tech_ta", placeholder="e.g. Gauge unsuitable, tolerance too large", label_visibility="collapsed", key="d4_nt")
            r1, r2, r3 = st.columns([2, 1, 1])
            with r1: st.markdown("**Cause Non-Detection · systematic**")
            with r2: d4_non_sys_date = st.date_input("D4_non_sys", key="d4_non_sys_date", label_visibility="collapsed")
            with r3: d4_non_sys_verified = st.checkbox("Verified", key="d4_non_sys_verified")
            d4_nicht_sys = st.text_area("D4_non_sys_ta", placeholder="e.g. Incomplete work instruction, escalation path missing", label_visibility="collapsed", key="d4_ns")

        # D5 - Corrective Measures (4 categories, each with own date)
        with st.expander("**D5 - Corrective Measures**", expanded=True):
            r1, r2 = st.columns([3, 1])
            with r1: st.markdown("**Corrective Measure Occurrence · technical**")
            with r2: d5_occ_tech_date = st.date_input("D5_occ_tech", key="d5_occ_tech_date", label_visibility="collapsed")
            d5_auftr_tech = st.text_area("D5_occ_tech_ta", placeholder="e.g. New bracket, maintenance plan", label_visibility="collapsed", key="d5_at")
            r1, r2 = st.columns([3, 1])
            with r1: st.markdown("**Corrective Measure Occurrence · systematic**")
            with r2: d5_occ_sys_date = st.date_input("D5_occ_sys", key="d5_occ_sys_date", label_visibility="collapsed")
            d5_auftr_sys = st.text_area("D5_occ_sys_ta", placeholder="e.g. FMEA update, process documentation", label_visibility="collapsed", key="d5_as")
            r1, r2 = st.columns([3, 1])
            with r1: st.markdown("**Corrective Measure Non-Detection · technical**")
            with r2: d5_non_tech_date = st.date_input("D5_non_tech", key="d5_non_tech_date", label_visibility="collapsed")
            d5_nicht_tech = st.text_area("D5_non_tech_ta", placeholder="e.g. Improve measuring system, 100% inspection", label_visibility="collapsed", key="d5_nt")
            r1, r2 = st.columns([3, 1])
            with r1: st.markdown("**Corrective Measure Non-Detection · systematic**")
            with r2: d5_non_sys_date = st.date_input("D5_non_sys", key="d5_non_sys_date", label_visibility="collapsed")
            d5_nicht_sys = st.text_area("D5_non_sys_ta", placeholder="e.g. Update work instruction, define escalation", label_visibility="collapsed", key="d5_ns")

        # D6 - Effectiveness Verification (4 categories, each with own date)
        with st.expander("**D6 - Verify Effectiveness**", expanded=True):
            r1, r2 = st.columns([3, 1])
            with r1: st.markdown("**Effectiveness Occurrence · technical**")
            with r2: d6_occ_tech_date = st.date_input("D6_occ_tech", key="d6_occ_tech_date", label_visibility="collapsed")
            d6_auftr_tech = st.text_area("D6_occ_tech_ta", placeholder="e.g. Sampling, Cpk measurement", label_visibility="collapsed", key="d6_at")
            r1, r2 = st.columns([3, 1])
            with r1: st.markdown("**Effectiveness Occurrence · systematic**")
            with r2: d6_occ_sys_date = st.date_input("D6_occ_sys", key="d6_occ_sys_date", label_visibility="collapsed")
            d6_auftr_sys = st.text_area("D6_occ_sys_ta", placeholder="e.g. FMEA review, process audit", label_visibility="collapsed", key="d6_as")
            r1, r2 = st.columns([3, 1])
            with r1: st.markdown("**Effectiveness Non-Detection · technical**")
            with r2: d6_non_tech_date = st.date_input("D6_non_tech", key="d6_non_tech_date", label_visibility="collapsed")
            d6_nicht_tech = st.text_area("D6_non_tech_ta", placeholder="e.g. MSA, gauge R&R", label_visibility="collapsed", key="d6_nt")
            r1, r2 = st.columns([3, 1])
            with r1: st.markdown("**Effectiveness Non-Detection · systematic**")
            with r2: d6_non_sys_date = st.date_input("D6_non_sys", key="d6_non_sys_date", label_visibility="collapsed")
            d6_nicht_sys = st.text_area("D6_non_sys_ta", placeholder="e.g. Inspection process audit, document review", label_visibility="collapsed", key="d6_ns")

        r1, r2 = st.columns([3, 1])
        with r1:
            st.markdown("**D7 - Preventive Measures**")
        with r2:
            d7_date = st.date_input("D7", key="d7_date", label_visibility="collapsed")
        d7 = st.text_area("D7_input", placeholder="e.g. FMEA update, sensor checks", label_visibility="collapsed", key="d7_ta")

        with st.expander("**D8 - Completion / Team Closure**", expanded=True):
            r1, r2 = st.columns([3, 1])
            with r1: st.markdown("**D8 - Completion**")
            with r2: d8_date = st.date_input("D8", key="d8_date", label_visibility="collapsed")
            d8_team_thanks = st.text_area("D8 Team Recognition", placeholder="e.g. Thanks to the team for their contribution...", label_visibility="collapsed", key="d8_team_thanks")
            d8_release = st.text_input("D8 Formal Release", placeholder="e.g. Released by: Quality Manager, Date", label_visibility="collapsed", key="d8_release")

    # Text generation logic
    def generate_vda_text(section, points):
        if not (points and points.strip()):
            return "—"
        prompt = f"""
        You are an expert in quality management according to VDA 6.3.
        Formulate the following bullet points for the 8D report section {section} in a professional manner.
        Use precise technical language. Respond in English.
        Bullet points: {points}
        """
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "system", "content": "You are a QA expert. Always respond in English."},
                      {"role": "user", "content": prompt}]
        )
        return response.choices[0].message.content

    # Ishikawa diagram logic (Mermaid code)
    def generate_ishikawa_code(d4_points):
        if not (d4_points and any(c.isalnum() for c in d4_points)):
            return "graph LR\n    A[No causes specified]"
        prompt = f"""
        Create a Mermaid flowchart for an Ishikawa/Fishbone-style cause analysis based on: {d4_points}.
        Use ONLY valid Mermaid flowchart syntax. Rules:
        - Start with: graph LR
        - Use simple node IDs: A, B, C, D, etc.
        - For labels with special chars use quotes: A["Man"] or B["Loose sensor"]
        - Avoid colons, semicolons, brackets inside labels - use hyphens instead
        - Structure: central problem node, then cause categories (Man, Machine, Material, Method, Environment, Measurement) as sub-nodes
        - Example: graph LR\\n    P[Problem]\\n    P --> M[Man]\\n    P --> K[Machine]\\n    M --> M1["Cause 1"]
        Output ONLY the raw Mermaid code, no markdown fences or explanation.
        """
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}]
        )
        code = response.choices[0].message.content.strip()
        # Strip markdown code fences if present
        if code.startswith("```"):
            lines = code.split("\n")
            if lines[0].startswith("```mermaid") or lines[0] == "```":
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            code = "\n".join(lines)
        return code

    # 5-Why diagram logic (4 paths aligned with D4/D5 categories)
    def generate_5why_code(d4_causes, d5_actions):
        """Generate Mermaid flowchart for 4 parallel 5-Why paths. Root of each path = D5 corrective action."""
        has_content = any(c and c.strip() for c in d4_causes.values()) or any(a and a.strip() for a in d5_actions.values())
        if not has_content:
            return "graph TB\n    A[No 5-Why data - enter D4 causes and D5 actions]"
        prompt = f"""
        Create a Mermaid flowchart for a 5-Why analysis with FOUR paths stacked VERTICALLY (portrait format).
        Each path flows top-to-bottom: D4 cause -> Why2 -> Why3 -> Why4 -> ROOT (D5 corrective action). ROOT = stop asking why.
        
        Path 1 - Occurrence (technical): "{d4_causes['occurrence_tech']}" -> ROOT: "{d5_actions['occurrence_tech']}"
        Path 2 - Occurrence (systematic): "{d4_causes['occurrence_sys']}" -> ROOT: "{d5_actions['occurrence_sys']}"
        Path 3 - Non-Detection (technical): "{d4_causes['nondet_tech']}" -> ROOT: "{d5_actions['nondet_tech']}"
        Path 4 - Non-Detection (systematic): "{d4_causes['nondet_sys']}" -> ROOT: "{d5_actions['nondet_sys']}"
        
        IMPORTANT: Use graph TB. Stack the 4 subgraphs vertically (one under the other) for tall/portrait layout. Use subgraph for each path. Node IDs: A1,A2,B1,B2,C1,C2,D1,D2. Quoted labels for spaces. No markdown fences.
        """
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}]
        )
        code = response.choices[0].message.content.strip()
        if code.startswith("```"):
            lines = code.split("\n")
            if lines[0].startswith("```mermaid") or lines[0] == "```":
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            code = "\n".join(lines)
        return code

    def mermaid_to_png(mermaid_code):
        """Convert Mermaid code to PNG bytes via Kroki.io API. Returns None on failure."""
        if not (mermaid_code and mermaid_code.strip() and any(c.isalnum() for c in mermaid_code)):
            return None
        # Strip %%{init:...}%% - Kroki may not support it
        code = "\n".join(
            line for line in mermaid_code.split("\n")
            if not line.strip().startswith("%%{")
        ).strip()
        if not code:
            return None
        try:
            body = json.dumps({
                "diagram_source": code,
                "diagram_type": "mermaid",
                "output_format": "png",
            }).encode("utf-8")
            req = urllib.request.Request(
                "https://kroki.io/",
                data=body,
                method="POST",
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": "Mozilla/5.0 (compatible; 8D-Report/1.0)",
                },
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                return resp.read()
        except Exception:
            return None

    def create_8d_excel(report_data):
        """Create professional 8D report as Excel workbook."""
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
            from openpyxl.drawing.image import Image as XLImage
        except ImportError:
            return None
        wb = Workbook()
        ws = wb.active
        ws.title = "8D Report"
        # Corporate colors
        header_fill = PatternFill(start_color="1E3A5F", end_color="1E3A5F", fill_type="solid")
        section_fill = PatternFill(start_color="2C5282", end_color="2C5282", fill_type="solid")
        sub_fill = PatternFill(start_color="E2E8F0", end_color="E2E8F0", fill_type="solid")
        thin_border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'), bottom=Side(style='thin'))
        # Title
        ws.merge_cells('A1:E1')
        ws['A1'] = "8D REPORT – VDA 6.3"
        ws['A1'].font = Font(bold=True, size=16, color="FFFFFF")
        ws['A1'].fill = header_fill
        ws['A1'].alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        row = 3
        # Metadata block
        meta = [
            ("Report No.", report_data.get("report_nr", "")),
            ("Part No.", report_data.get("part_nr", "")),
            ("Customer", report_data.get("customer", "")),
            ("Team Lead", report_data.get("team_lead", "")),
            ("Date Opened", report_data.get("date_opened", "")),
            ("Date Closed", report_data.get("date_closed", "")),
        ]
        for lbl, val in meta:
            if lbl or val:
                ws[f'A{row}'] = lbl
                ws[f'A{row}'].font = Font(bold=True, size=9)
                ws[f'B{row}'] = val or "—"
                ws.merge_cells(f'B{row}:E{row}')
                row += 1
        row += 1
        sections = [
            ("D1 – Form Team", report_data.get("d1", "—"), report_data.get("d1_date", "")),
            ("D2 – Describe Problem", report_data.get("d2", "—"), report_data.get("d2_date", "")),
            ("D3 – Immediate Actions", report_data.get("d3", "—"), report_data.get("d3_date", "")),
        ]
        for title, content, date_val in sections:
            ws[f'A{row}'] = title
            ws[f'A{row}'].font = Font(bold=True, size=11, color="FFFFFF")
            ws[f'A{row}'].fill = section_fill
            ws[f'A{row}'].alignment = Alignment(horizontal='left', vertical='center')
            ws.merge_cells(f'A{row}:D{row}')
            if date_val:
                ws[f'E{row}'] = date_val
                ws[f'E{row}'].font = Font(bold=True, size=11, color="FFFFFF")
                ws[f'E{row}'].fill = section_fill
                ws[f'E{row}'].alignment = Alignment(horizontal='right', vertical='center')
            row += 1
            ws[f'A{row}'] = content
            ws[f'A{row}'].alignment = Alignment(wrap_text=True, vertical='top')
            ws.merge_cells(f'A{row}:E{row}')
            row += 2
        # D4
        ws[f'A{row}'] = "D4 – Root Cause Analysis"
        ws[f'A{row}'].font = Font(bold=True, size=11, color="FFFFFF")
        ws[f'A{row}'].fill = section_fill
        ws[f'A{row}'].alignment = Alignment(horizontal='left', vertical='center')
        ws.merge_cells(f'A{row}:E{row}')
        row += 1
        for sub, content, date_val, verified in [
            ("Cause Occurrence (technical)", report_data.get("d4_occ_tech", "—"), report_data.get("d4_occ_tech_date", ""), report_data.get("d4_occ_tech_verified", False)),
            ("Cause Occurrence (systematic)", report_data.get("d4_occ_sys", "—"), report_data.get("d4_occ_sys_date", ""), report_data.get("d4_occ_sys_verified", False)),
            ("Cause Non-Detection (technical)", report_data.get("d4_non_tech", "—"), report_data.get("d4_non_tech_date", ""), report_data.get("d4_non_tech_verified", False)),
            ("Cause Non-Detection (systematic)", report_data.get("d4_non_sys", "—"), report_data.get("d4_non_sys_date", ""), report_data.get("d4_non_sys_verified", False)),
        ]:
            v_label = " (Verified)" if verified else ""
            ws[f'A{row}'] = sub + v_label
            ws[f'A{row}'].font = Font(bold=True, size=10)
            ws[f'A{row}'].fill = sub_fill
            ws[f'A{row}'].alignment = Alignment(horizontal='left', vertical='center')
            ws.merge_cells(f'A{row}:D{row}')
            if date_val:
                ws[f'E{row}'] = date_val
                ws[f'E{row}'].font = Font(bold=True, size=10)
                ws[f'E{row}'].fill = sub_fill
                ws[f'E{row}'].alignment = Alignment(horizontal='right', vertical='center')
            row += 1
            ws[f'A{row}'] = content
            ws[f'A{row}'].alignment = Alignment(wrap_text=True, vertical='top')
            ws.merge_cells(f'A{row}:E{row}')
            row += 1
        row += 1
        ws[f'A{row}'] = "Ishikawa Analysis"
        ws[f'A{row}'].font = Font(bold=True, size=10)
        ws[f'A{row}'].fill = sub_fill
        ws.merge_cells(f'A{row}:E{row}')
        row += 1
        excel_temp_files = []
        ishikawa_png = mermaid_to_png(report_data.get("ishikawa_code", ""))
        if ishikawa_png:
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                tmp.write(ishikawa_png)
                excel_temp_files.append(tmp.name)
            img = XLImage(excel_temp_files[-1])
            r = min(600 / max(1, img.width), 400 / max(1, img.height), 1)
            img.width, img.height = int(img.width * r), int(img.height * r)
            ws.add_image(img, f'A{row}')
            row += 25  # Space for image
        else:
            ws[f'A{row}'] = report_data.get("ishikawa_code", "(Render failed – see web view)")
            ws[f'A{row}'].alignment = Alignment(wrap_text=True, vertical='top')
            ws.merge_cells(f'A{row}:E{row}')
            row += 2
        row += 1
        ws[f'A{row}'] = "5-Why Analysis"
        ws[f'A{row}'].font = Font(bold=True, size=10)
        ws[f'A{row}'].fill = sub_fill
        ws.merge_cells(f'A{row}:E{row}')
        row += 1
        fivewhy_png = mermaid_to_png(report_data.get("five_why_code", ""))
        if fivewhy_png:
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                tmp.write(fivewhy_png)
                excel_temp_files.append(tmp.name)
            img = XLImage(excel_temp_files[-1])
            r = min(600 / max(1, img.width), 400 / max(1, img.height), 1)
            img.width, img.height = int(img.width * r), int(img.height * r)
            ws.add_image(img, f'A{row}')
            row += 25
        else:
            ws[f'A{row}'] = report_data.get("five_why_code", "(Render failed – see web view)")
            ws[f'A{row}'].alignment = Alignment(wrap_text=True, vertical='top')
            ws.merge_cells(f'A{row}:E{row}')
            row += 2
        row += 2
        # D5
        ws[f'A{row}'] = "D5 – Corrective Measures"
        ws[f'A{row}'].font = Font(bold=True, size=11, color="FFFFFF")
        ws[f'A{row}'].fill = section_fill
        ws[f'A{row}'].alignment = Alignment(horizontal='left', vertical='center')
        ws.merge_cells(f'A{row}:E{row}')
        row += 1
        for sub, content, date_val in [
            ("Occurrence (technical)", report_data.get("d5_occ_tech", "—"), report_data.get("d5_occ_tech_date", "")),
            ("Occurrence (systematic)", report_data.get("d5_occ_sys", "—"), report_data.get("d5_occ_sys_date", "")),
            ("Non-Detection (technical)", report_data.get("d5_non_tech", "—"), report_data.get("d5_non_tech_date", "")),
            ("Non-Detection (systematic)", report_data.get("d5_non_sys", "—"), report_data.get("d5_non_sys_date", "")),
        ]:
            ws[f'A{row}'] = sub
            ws[f'A{row}'].font = Font(bold=True, size=10)
            ws[f'A{row}'].fill = sub_fill
            ws[f'A{row}'].alignment = Alignment(horizontal='left', vertical='center')
            ws.merge_cells(f'A{row}:D{row}')
            if date_val:
                ws[f'E{row}'] = date_val
                ws[f'E{row}'].font = Font(bold=True, size=10)
                ws[f'E{row}'].fill = sub_fill
                ws[f'E{row}'].alignment = Alignment(horizontal='right', vertical='center')
            row += 1
            ws[f'A{row}'] = content
            ws[f'A{row}'].alignment = Alignment(wrap_text=True, vertical='top')
            ws.merge_cells(f'A{row}:E{row}')
            row += 1
        row += 1
        # D6
        ws[f'A{row}'] = "D6 – Verify Effectiveness"
        ws[f'A{row}'].font = Font(bold=True, size=11, color="FFFFFF")
        ws[f'A{row}'].fill = section_fill
        ws[f'A{row}'].alignment = Alignment(horizontal='left', vertical='center')
        ws.merge_cells(f'A{row}:E{row}')
        row += 1
        for sub, content, date_val in [
            ("Occurrence (technical)", report_data.get("d6_occ_tech", "—"), report_data.get("d6_occ_tech_date", "")),
            ("Occurrence (systematic)", report_data.get("d6_occ_sys", "—"), report_data.get("d6_occ_sys_date", "")),
            ("Non-Detection (technical)", report_data.get("d6_non_tech", "—"), report_data.get("d6_non_tech_date", "")),
            ("Non-Detection (systematic)", report_data.get("d6_non_sys", "—"), report_data.get("d6_non_sys_date", "")),
        ]:
            ws[f'A{row}'] = sub
            ws[f'A{row}'].font = Font(bold=True, size=10)
            ws[f'A{row}'].fill = sub_fill
            ws[f'A{row}'].alignment = Alignment(horizontal='left', vertical='center')
            ws.merge_cells(f'A{row}:D{row}')
            if date_val:
                ws[f'E{row}'] = date_val
                ws[f'E{row}'].font = Font(bold=True, size=10)
                ws[f'E{row}'].fill = sub_fill
                ws[f'E{row}'].alignment = Alignment(horizontal='right', vertical='center')
            row += 1
            ws[f'A{row}'] = content
            ws[f'A{row}'].alignment = Alignment(wrap_text=True, vertical='top')
            ws.merge_cells(f'A{row}:E{row}')
            row += 1
        row += 1
        # D7
        ws[f'A{row}'] = "D7 – Preventive Measures (Risk Analysis)"
        ws[f'A{row}'].font = Font(bold=True, size=11, color="FFFFFF")
        ws[f'A{row}'].fill = section_fill
        ws[f'A{row}'].alignment = Alignment(horizontal='left', vertical='center')
        ws.merge_cells(f'A{row}:D{row}')
        if report_data.get("d7_date"):
            ws[f'E{row}'] = report_data.get("d7_date")
            ws[f'E{row}'].font = Font(bold=True, size=11, color="FFFFFF")
            ws[f'E{row}'].fill = section_fill
            ws[f'E{row}'].alignment = Alignment(horizontal='right', vertical='center')
        row += 1
        ws[f'A{row}'] = report_data.get("d7", "—")
        ws[f'A{row}'].alignment = Alignment(wrap_text=True, vertical='top')
        ws.merge_cells(f'A{row}:E{row}')
        row += 2
        # D8
        ws[f'A{row}'] = "D8 – Completion / Team Closure"
        ws[f'A{row}'].font = Font(bold=True, size=11, color="FFFFFF")
        ws[f'A{row}'].fill = section_fill
        ws[f'A{row}'].alignment = Alignment(horizontal='left', vertical='center')
        ws.merge_cells(f'A{row}:D{row}')
        if report_data.get("d8_date"):
            ws[f'E{row}'] = report_data.get("d8_date")
            ws[f'E{row}'].font = Font(bold=True, size=11, color="FFFFFF")
            ws[f'E{row}'].fill = section_fill
            ws[f'E{row}'].alignment = Alignment(horizontal='right', vertical='center')
        row += 1
        ws[f'A{row}'] = report_data.get("d8_team", "—")
        ws[f'A{row}'].alignment = Alignment(wrap_text=True, vertical='top')
        ws.merge_cells(f'A{row}:E{row}')
        row += 1
        if report_data.get("d8_release"):
            ws[f'A{row}'] = f"Formal release: {report_data.get('d8_release', '')}"
            ws[f'A{row}'].font = Font(italic=True, size=10)
            ws.merge_cells(f'A{row}:E{row}')
            row += 1
        ws.column_dimensions['A'].width = 60
        ws.column_dimensions['E'].width = 12
        buf = BytesIO()
        wb.save(buf)
        for p in excel_temp_files:
            try:
                os.unlink(p)
            except OSError:
                pass
        buf.seek(0)
        return buf.getvalue()

    def create_8d_pdf(report_data):
        """Create professional 8D report as PDF."""
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import cm
            from reportlab.lib.colors import HexColor  # noqa: F401
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image as RLImage, Table, TableStyle
        except ImportError:
            return None
        buf = BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=2*cm, leftMargin=2*cm, topMargin=2*cm, bottomMargin=2*cm)
        styles = getSampleStyleSheet()
        primary = HexColor('#1E3A5F')
        secondary = HexColor('#2C5282')
        story = []
        title_style = ParagraphStyle(name='Title', parent=styles['Heading1'], fontSize=18, textColor=primary, spaceAfter=20)
        story.append(Paragraph("8D REPORT – VDA 6.3", title_style))
        story.append(Paragraph("Quality Management · Professional Report", styles['Normal']))
        story.append(Spacer(1, 0.3*cm))
        # Metadata
        meta_lines = []
        for k, v in [("Report No.", report_data.get("report_nr", "")), ("Part No.", report_data.get("part_nr", "")),
                     ("Customer", report_data.get("customer", "")), ("Team Lead", report_data.get("team_lead", "")),
                     ("Date Opened", report_data.get("date_opened", "")), ("Date Closed", report_data.get("date_closed", ""))]:
            if v:
                meta_lines.append(f"{k}: {v}")
        if meta_lines:
            story.append(Paragraph("<br/>".join(meta_lines), styles['Normal']))
            story.append(Spacer(1, 0.3*cm))
        def add_section(title, content, date_val=""):
            if date_val:
                t = Table([[Paragraph(f"<b><font color='#1E3A5F'>{title}</font></b>", styles['Heading2']),
                           Paragraph(f"<b><font color='#1E3A5F'>{date_val}</font></b>", styles['Normal'])]], colWidths=[14*cm, 3*cm])
                t.setStyle(TableStyle([('ALIGN', (1, 0), (1, 0), 'RIGHT')]))
                story.append(t)
            else:
                story.append(Paragraph(f"<b><font color='#1E3A5F'>{title}</font></b>", styles['Heading2']))
            story.append(Paragraph(content.replace('\n', '<br/>'), styles['Normal']))
            story.append(Spacer(1, 0.3*cm))
        add_section("D1 – Form Team", report_data.get("d1", "—"), report_data.get("d1_date", ""))
        add_section("D2 – Describe Problem", report_data.get("d2", "—"), report_data.get("d2_date", ""))
        add_section("D3 – Immediate Actions", report_data.get("d3", "—"), report_data.get("d3_date", ""))
        story.append(Paragraph("<b><font color='#1E3A5F'>D4 – Root Cause Analysis</font></b>", styles['Heading2']))
        for sub, content, date_val, verified in [
            ("Cause Occurrence (technical)", report_data.get("d4_occ_tech", "—"), report_data.get("d4_occ_tech_date", ""), report_data.get("d4_occ_tech_verified", False)),
            ("Cause Occurrence (systematic)", report_data.get("d4_occ_sys", "—"), report_data.get("d4_occ_sys_date", ""), report_data.get("d4_occ_sys_verified", False)),
            ("Cause Non-Detection (technical)", report_data.get("d4_non_tech", "—"), report_data.get("d4_non_tech_date", ""), report_data.get("d4_non_tech_verified", False)),
            ("Cause Non-Detection (systematic)", report_data.get("d4_non_sys", "—"), report_data.get("d4_non_sys_date", ""), report_data.get("d4_non_sys_verified", False)),
        ]:
            sub_label = f"{sub} (Verified)" if verified else sub
            if date_val:
                t = Table([[Paragraph(f"<i>{sub_label}</i>", styles['Normal']), Paragraph(f"<i>{date_val}</i>", styles['Normal'])]], colWidths=[14*cm, 3*cm])
                t.setStyle(TableStyle([('ALIGN', (1, 0), (1, 0), 'RIGHT')]))
                story.append(t)
            else:
                story.append(Paragraph(f"<i>{sub_label}</i>", styles['Normal']))
            story.append(Paragraph(content.replace('\n', '<br/>'), styles['Normal']))
            story.append(Spacer(1, 0.2*cm))
        temp_files = []
        ishikawa_png = mermaid_to_png(report_data.get("ishikawa_code", ""))
        if ishikawa_png:
            story.append(Paragraph("<b>Ishikawa Analysis</b>", styles['Normal']))
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                tmp.write(ishikawa_png)
                temp_files.append(tmp.name)
            story.append(RLImage(temp_files[-1], width=14*cm, height=8*cm))
            story.append(Spacer(1, 0.3*cm))
        fivewhy_png = mermaid_to_png(report_data.get("five_why_code", ""))
        if fivewhy_png:
            story.append(Paragraph("<b>5-Why Analysis</b>", styles['Normal']))
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                tmp.write(fivewhy_png)
                temp_files.append(tmp.name)
            story.append(RLImage(temp_files[-1], width=14*cm, height=8*cm))
        story.append(Spacer(1, 0.3*cm))
        story.append(Paragraph("<b><font color='#1E3A5F'>D5 – Corrective Measures</font></b>", styles['Heading2']))
        for sub, content, date_val in [
            ("Occurrence (technical)", report_data.get("d5_occ_tech", "—"), report_data.get("d5_occ_tech_date", "")),
            ("Occurrence (systematic)", report_data.get("d5_occ_sys", "—"), report_data.get("d5_occ_sys_date", "")),
            ("Non-Detection (technical)", report_data.get("d5_non_tech", "—"), report_data.get("d5_non_tech_date", "")),
            ("Non-Detection (systematic)", report_data.get("d5_non_sys", "—"), report_data.get("d5_non_sys_date", "")),
        ]:
            if date_val:
                t = Table([[Paragraph(f"<i>{sub}</i>", styles['Normal']), Paragraph(f"<i>{date_val}</i>", styles['Normal'])]], colWidths=[14*cm, 3*cm])
                t.setStyle(TableStyle([('ALIGN', (1, 0), (1, 0), 'RIGHT')]))
                story.append(t)
            else:
                story.append(Paragraph(f"<i>{sub}</i>", styles['Normal']))
            story.append(Paragraph(content.replace('\n', '<br/>'), styles['Normal']))
            story.append(Spacer(1, 0.2*cm))
        story.append(Paragraph("<b><font color='#1E3A5F'>D6 – Verify Effectiveness</font></b>", styles['Heading2']))
        for sub, content, date_val in [
            ("Occurrence (technical)", report_data.get("d6_occ_tech", "—"), report_data.get("d6_occ_tech_date", "")),
            ("Occurrence (systematic)", report_data.get("d6_occ_sys", "—"), report_data.get("d6_occ_sys_date", "")),
            ("Non-Detection (technical)", report_data.get("d6_non_tech", "—"), report_data.get("d6_non_tech_date", "")),
            ("Non-Detection (systematic)", report_data.get("d6_non_sys", "—"), report_data.get("d6_non_sys_date", "")),
        ]:
            if date_val:
                t = Table([[Paragraph(f"<i>{sub}</i>", styles['Normal']), Paragraph(f"<i>{date_val}</i>", styles['Normal'])]], colWidths=[14*cm, 3*cm])
                t.setStyle(TableStyle([('ALIGN', (1, 0), (1, 0), 'RIGHT')]))
                story.append(t)
            else:
                story.append(Paragraph(f"<i>{sub}</i>", styles['Normal']))
            story.append(Paragraph(content.replace('\n', '<br/>'), styles['Normal']))
            story.append(Spacer(1, 0.2*cm))
        add_section("D7 – Preventive Measures (Risk Analysis)", report_data.get("d7", "—"), report_data.get("d7_date", ""))
        add_section("D8 – Completion / Team Closure", (report_data.get("d8_team", "—") or "—") + (f"\n\nFormal release: {report_data.get('d8_release', '')}" if report_data.get("d8_release") else ""), report_data.get("d8_date", ""))
        if report_data.get("d8_release"):
            story.append(Paragraph(f"<i>Formal release: {report_data.get('d8_release', '')}</i>", styles['Normal']))
        story.append(Spacer(1, 0.3*cm))
        doc.build(story)
        for p in temp_files:
            try:
                os.unlink(p)
            except OSError:
                pass
        buf.seek(0)
        return buf.getvalue()

    st.markdown("---")
    with st.expander("**Datenschutzerklärung / Privacy Notice**", expanded=False):
        st.markdown("**Deutsch**")
        st.markdown("""
        **Verantwortlicher:** Der Betreiber dieser Anwendung (Sie bzw. Ihr Unternehmen).

        **Verarbeitete Daten:** Alle von Ihnen eingegebenen Daten (Report-Metadaten, Stichpunkte D1–D8) werden verarbeitet.

        **Zweck:** Erstellung professioneller 8D-Reports per KI-Generierung.

        **Empfänger / Datenübermittlung:**
        - **OpenAI (USA):** Ihre Eingaben werden an die OpenAI-API zur Text- und Diagrammgenerierung übermittelt. Es erfolgt eine Übermittlung in ein Drittland (USA). OpenAI verarbeitet Daten gemäß dessen Datenschutzbestimmungen.
        - **Kroki.io:** Mermaid-Diagrammcode wird zur PNG-Konvertierung an Kroki.io übermittelt.

        **Speicherung:** Keine dauerhafte Speicherung auf diesem Server. Daten verbleiben nur während Ihrer Browsersitzung.

        **Rechtsgrundlage:** Art. 6 Abs. 1 lit. a DSGVO (Einwilligung) – durch Aktivierung der Checkbox bestätigen Sie Ihre Einwilligung.

        **Ihre Rechte:** Auskunft, Berichtigung, Löschung, Einschränkung, Widerspruch, Datenübertragbarkeit – Kontakt zum Verantwortlichen.

        **Weitere Infos:** [OpenAI Privacy Policy](https://openai.com/policies/privacy-policy)
        """)
        st.markdown("---")
        st.markdown("**English**")
        st.markdown("""
        **Data Controller:** The operator of this application (you or your company).

        **Data Processed:** All data you enter (report metadata, bullet points D1–D8) is processed.

        **Purpose:** Creation of professional 8D reports via AI generation.

        **Recipients / Data Transfer:**
        - **OpenAI (USA):** Your inputs are sent to the OpenAI API for text and diagram generation. Data is transferred to a third country (USA). OpenAI processes data in accordance with its privacy policy.
        - **Kroki.io:** Mermaid diagram code is sent to Kroki.io for PNG conversion.

        **Storage:** No persistent storage on this server. Data remains only during your browser session.

        **Legal Basis:** Art. 6(1)(a) GDPR (consent) – by checking the box you confirm your consent.

        **Your Rights:** Access, rectification, erasure, restriction, objection, data portability – contact the data controller.

        **Further Information:** [OpenAI Privacy Policy](https://openai.com/policies/privacy-policy)
        """)
    consent = st.checkbox(
        "Ich habe die Datenschutzerklärung gelesen und stimme der Verarbeitung meiner Daten zu. / I have read the privacy notice and consent to the processing of my data.",
        key="gdpr_consent"
    )
    if not consent:
        st.button("Generate 8D Report", type="primary", disabled=True)
        st.info("Bitte bestätigen Sie die Datenschutzerklärung, um fortzufahren. / Please confirm the privacy notice to continue.")
    else:
        generate_clicked = st.button("Generate 8D Report", type="primary")
        if generate_clicked:
            try:
                with st.spinner('Creating report...'):
                    # Build D2 from 5W2H
                    d2_combined = "\n".join([f"{k}: {v}" for k, v in [
                        ("Who", d2_who), ("What", d2_what), ("Where", d2_where), ("When", d2_when),
                        ("Why", d2_why), ("How", d2_how), ("How many", d2_how_many)
                    ] if v and v.strip()]) or "—"
                # Generate texts
                d1_final = generate_vda_text("D1 (Form Team)", d1)
                d2_final = generate_vda_text("D2 (Describe Problem – 5W2H)", d2_combined)
                d3_final = generate_vda_text("D3 (Immediate Actions)", d3)

                # D4 - 4 sub-sections
                d4_auftr_tech_final = generate_vda_text("D4 Cause Occurrence (technical)", d4_auftr_tech)
                d4_auftr_sys_final = generate_vda_text("D4 Cause Occurrence (systematic)", d4_auftr_sys)
                d4_nicht_tech_final = generate_vda_text("D4 Cause Non-Detection (technical)", d4_nicht_tech)
                d4_nicht_sys_final = generate_vda_text("D4 Cause Non-Detection (systematic)", d4_nicht_sys)

                # D5 - 4 sub-sections
                d5_auftr_tech_final = generate_vda_text("D5 Corrective Measure Occurrence (technical)", d5_auftr_tech)
                d5_auftr_sys_final = generate_vda_text("D5 Corrective Measure Occurrence (systematic)", d5_auftr_sys)
                d5_nicht_tech_final = generate_vda_text("D5 Corrective Measure Non-Detection (technical)", d5_nicht_tech)
                d5_nicht_sys_final = generate_vda_text("D5 Corrective Measure Non-Detection (systematic)", d5_nicht_sys)

                # D6 - 4 sub-sections
                d6_auftr_tech_final = generate_vda_text("D6 Effectiveness Occurrence (technical)", d6_auftr_tech)
                d6_auftr_sys_final = generate_vda_text("D6 Effectiveness Occurrence (systematic)", d6_auftr_sys)
                d6_nicht_tech_final = generate_vda_text("D6 Effectiveness Non-Detection (technical)", d6_nicht_tech)
                d6_nicht_sys_final = generate_vda_text("D6 Effectiveness Non-Detection (systematic)", d6_nicht_sys)

                d7_final = generate_vda_text("D7 (Preventive Measures)", d7)
                d8_team_final = generate_vda_text("D8 (Team Recognition / Completion)", d8_team_thanks) if (d8_team_thanks and d8_team_thanks.strip()) else (d8_team_thanks or "—")

                # Ishikawa from all D4 causes
                d4_combined = f"Occurrence technical: {d4_auftr_tech}\nOccurrence systematic: {d4_auftr_sys}\nNon-detection technical: {d4_nicht_tech}\nNon-detection systematic: {d4_nicht_sys}"
                ishikawa_code = generate_ishikawa_code(d4_combined)

                # 5-Why diagram (4 paths, root of each = D5 corrective action)
                d4_causes = {
                    "occurrence_tech": d4_auftr_tech or "(not specified)",
                    "occurrence_sys": d4_auftr_sys or "(not specified)",
                    "nondet_tech": d4_nicht_tech or "(not specified)",
                    "nondet_sys": d4_nicht_sys or "(not specified)",
                }
                d5_actions = {
                    "occurrence_tech": d5_auftr_tech or "(not specified)",
                    "occurrence_sys": d5_auftr_sys or "(not specified)",
                    "nondet_tech": d5_nicht_tech or "(not specified)",
                    "nondet_sys": d5_nicht_sys or "(not specified)",
                }
                five_why_code = generate_5why_code(d4_causes, d5_actions)

                # Store report for download and display
                def _date_str(d):
                    return d.strftime("%Y-%m-%d") if hasattr(d, 'strftime') else str(d) if d else ""
                st.session_state['8d_report'] = {
                    "report_nr": report_nr or "",
                    "part_nr": part_nr or "",
                    "customer": customer or "",
                    "team_lead": team_lead or "",
                    "date_opened": _date_str(date_opened),
                    "date_closed": _date_str(date_closed),
                    "d1": d1_final, "d1_date": _date_str(d1_date),
                    "d2": d2_final, "d2_date": _date_str(d2_date),
                    "d3": d3_final, "d3_date": _date_str(d3_date),
                    "d4_occ_tech": d4_auftr_tech_final, "d4_occ_tech_date": _date_str(d4_occ_tech_date), "d4_occ_tech_verified": d4_occ_tech_verified,
                    "d4_occ_sys": d4_auftr_sys_final, "d4_occ_sys_date": _date_str(d4_occ_sys_date), "d4_occ_sys_verified": d4_occ_sys_verified,
                    "d4_non_tech": d4_nicht_tech_final, "d4_non_tech_date": _date_str(d4_non_tech_date), "d4_non_tech_verified": d4_non_tech_verified,
                    "d4_non_sys": d4_nicht_sys_final, "d4_non_sys_date": _date_str(d4_non_sys_date), "d4_non_sys_verified": d4_non_sys_verified,
                    "d5_occ_tech": d5_auftr_tech_final, "d5_occ_tech_date": _date_str(d5_occ_tech_date),
                    "d5_occ_sys": d5_auftr_sys_final, "d5_occ_sys_date": _date_str(d5_occ_sys_date),
                    "d5_non_tech": d5_nicht_tech_final, "d5_non_tech_date": _date_str(d5_non_tech_date),
                    "d5_non_sys": d5_nicht_sys_final, "d5_non_sys_date": _date_str(d5_non_sys_date),
                    "d6_occ_tech": d6_auftr_tech_final, "d6_occ_tech_date": _date_str(d6_occ_tech_date),
                    "d6_occ_sys": d6_auftr_sys_final, "d6_occ_sys_date": _date_str(d6_occ_sys_date),
                    "d6_non_tech": d6_nicht_tech_final, "d6_non_tech_date": _date_str(d6_non_tech_date),
                    "d6_non_sys": d6_nicht_sys_final, "d6_non_sys_date": _date_str(d6_non_sys_date),
                    "d7": d7_final, "d7_date": _date_str(d7_date),
                    "d8_team": d8_team_final, "d8_release": d8_release or "", "d8_date": _date_str(d8_date),
                    "ishikawa_code": ishikawa_code, "five_why_code": five_why_code,
                }
                st.rerun()
            except OpenAIAuthError:
                st.error(
                    "**API-Schlüssel ungültig (401).** Der OpenAI API-Schlüssel wurde abgelehnt. "
                    "Bitte prüfen Sie: (1) Neuen Schlüssel unter [platform.openai.com](https://platform.openai.com/account/api-keys) erstellt? "
                    "(2) .env aktualisiert und App neu gestartet? (3) Billing aktiv?"
                )
            except Exception as e:
                st.error(f"**Fehler bei der Generierung:** {str(e)[:300]}")

    if '8d_report' in st.session_state:
        report = st.session_state['8d_report']
        with col2:
            st.markdown('<p class="section-title">Generated VDA Report</p>', unsafe_allow_html=True)
            if report.get("report_nr") or report.get("part_nr") or report.get("customer") or report.get("team_lead") or report.get("date_opened") or report.get("date_closed"):
                with st.expander("Report Metadata", expanded=False):
                    for k, v in [("Report No.", report.get("report_nr")), ("Part No.", report.get("part_nr")),
                                 ("Customer", report.get("customer")), ("Team Lead", report.get("team_lead")),
                                 ("Date Opened", report.get("date_opened")), ("Date Closed", report.get("date_closed"))]:
                        if v:
                            st.caption(f"**{k}** {v}")
            c1, c2 = st.columns([3, 1])
            with c1: st.success("**D1 - Form Team**")
            with c2: st.caption(report.get("d1_date", "") if report.get("d1_date") else "")
            st.write(report["d1"])

            c1, c2 = st.columns([3, 1])
            with c1: st.success("**D2 - Describe Problem**")
            with c2: st.caption(report.get("d2_date", "") if report.get("d2_date") else "")
            st.write(report["d2"])

            c1, c2 = st.columns([3, 1])
            with c1: st.success("**D3 - Immediate Actions**")
            with c2: st.caption(report.get("d3_date", "") if report.get("d3_date") else "")
            st.write(report["d3"])

            st.success("**D4 - Root Cause Analysis**")
            def _d4_row(label, content, date_val, verified):
                v = " ✓ Verified" if verified else ""
                c1, c2 = st.columns([3, 1])
                with c1: st.markdown(f"*{label}{v}*")
                with c2: st.caption(date_val or "")
                st.write(content)
            _d4_row("Cause Occurrence (technical)", report["d4_occ_tech"], report.get("d4_occ_tech_date"), report.get("d4_occ_tech_verified", False))
            _d4_row("Cause Occurrence (systematic)", report["d4_occ_sys"], report.get("d4_occ_sys_date"), report.get("d4_occ_sys_verified", False))
            _d4_row("Cause Non-Detection (technical)", report["d4_non_tech"], report.get("d4_non_tech_date"), report.get("d4_non_tech_verified", False))
            _d4_row("Cause Non-Detection (systematic)", report["d4_non_sys"], report.get("d4_non_sys_date"), report.get("d4_non_sys_verified", False))

            st.info("**Ishikawa Analysis:**")
            mermaid_safe = (report.get("ishikawa_code", "") or ""
                ).replace("</script>", "").replace("</div>", "").replace("```mermaid", "").replace("```", "").strip()
            mermaid_html = f'''
                <script src="https://cdn.jsdelivr.net/npm/mermaid@9.4.3/dist/mermaid.min.js"></script>
                <style>
                  #mermaid-ishikawa-container {{
                    width: 100%;
                    min-height: 420px;
                    overflow: auto;
                    text-align: center;
                    background: #fafbfc;
                    padding: 20px;
                    box-sizing: border-box;
                  }}
                  #mermaid-ishikawa-container .mermaid svg {{
                    max-width: 100%;
                  }}
                </style>
                <div id="mermaid-ishikawa-container">
                <div class="mermaid">
                {mermaid_safe}
                </div>
                </div>
                <script>
                  mermaid.initialize({{
                    startOnLoad: true,
                    theme: 'base',
                    themeVariables: {{
                      fontSize: '20px',
                      fontFamily: 'arial, sans-serif',
                      primaryTextColor: '#333',
                      primaryFontSize: '20px',
                      nodeBorder: '#2c5282'
                    }},
                    flowchart: {{
                      nodeSpacing: 50,
                      rankSpacing: 50
                    }},
                    suppressErrors: true
                  }});
                </script>
                '''
            components.html(mermaid_html, height=480, scrolling=True)
            with st.expander("View / copy Mermaid code"):
                st.code(report.get("ishikawa_code", ""), language="mermaid")

            st.info("**5-Why Analysis:**")
            st.caption("Four paths aligned with D4 Root Cause and D5 Corrective Action. Root of each path = corresponding D5 measure.")
            five_why_safe = (report.get("five_why_code", "") or ""
                ).replace("</script>", "").replace("</div>", "").replace("```mermaid", "").replace("```", "").strip()
            mermaid_init = r"%%{init: {'theme': 'base', 'themeVariables': {'fontSize': '16px', 'primaryFontSize': '16px'}, 'flowchart': {'nodeSpacing': 50, 'rankSpacing': 50}}}%%" + "\n"
            five_why_with_config = mermaid_init + five_why_safe
            five_why_html = f'''
                <script src="https://cdn.jsdelivr.net/npm/mermaid@9.4.3/dist/mermaid.min.js"></script>
                <style>
                  #mermaid-5why-container {{
                    width: 100%;
                    overflow: auto;
                    text-align: center;
                    background: #fafbfc;
                    padding: 20px;
                    box-sizing: border-box;
                  }}
                  #mermaid-5why-container .mermaid {{
                    display: flex;
                    justify-content: center;
                  }}
                  #mermaid-5why-container .mermaid svg {{
                    max-width: 100%;
                    height: auto;
                    object-fit: contain;
                  }}
                </style>
                <div id="mermaid-5why-container">
                <div class="mermaid">
                {five_why_with_config}
                </div>
                </div>
                <script>
                  mermaid.initialize({{ startOnLoad: true, suppressErrors: true }});
                </script>
                '''
            components.html(five_why_html, height=520, scrolling=True)
            with st.expander("View / copy 5-Why Mermaid code"):
                st.code(report.get("five_why_code", ""), language="mermaid")

            st.success("**D5 - Corrective Measures**")
            c1, c2 = st.columns([3, 1])
            with c1: st.markdown("*Occurrence (technical)*")
            with c2: st.caption(report.get("d5_occ_tech_date", "") or "")
            st.write(report["d5_occ_tech"])
            c1, c2 = st.columns([3, 1])
            with c1: st.markdown("*Occurrence (systematic)*")
            with c2: st.caption(report.get("d5_occ_sys_date", "") or "")
            st.write(report["d5_occ_sys"])
            c1, c2 = st.columns([3, 1])
            with c1: st.markdown("*Non-Detection (technical)*")
            with c2: st.caption(report.get("d5_non_tech_date", "") or "")
            st.write(report["d5_non_tech"])
            c1, c2 = st.columns([3, 1])
            with c1: st.markdown("*Non-Detection (systematic)*")
            with c2: st.caption(report.get("d5_non_sys_date", "") or "")
            st.write(report["d5_non_sys"])

            st.success("**D6 - Verify Effectiveness**")
            c1, c2 = st.columns([3, 1])
            with c1: st.markdown("*Occurrence (technical)*")
            with c2: st.caption(report.get("d6_occ_tech_date", "") or "")
            st.write(report["d6_occ_tech"])
            c1, c2 = st.columns([3, 1])
            with c1: st.markdown("*Occurrence (systematic)*")
            with c2: st.caption(report.get("d6_occ_sys_date", "") or "")
            st.write(report["d6_occ_sys"])
            c1, c2 = st.columns([3, 1])
            with c1: st.markdown("*Non-Detection (technical)*")
            with c2: st.caption(report.get("d6_non_tech_date", "") or "")
            st.write(report["d6_non_tech"])
            c1, c2 = st.columns([3, 1])
            with c1: st.markdown("*Non-Detection (systematic)*")
            with c2: st.caption(report.get("d6_non_sys_date", "") or "")
            st.write(report["d6_non_sys"])

            c1, c2 = st.columns([3, 1])
            with c1: st.success("**D7 - Preventive Measures (Risk Analysis)**")
            with c2: st.caption(report.get("d7_date", "") if report.get("d7_date") else "")
            st.write(report["d7"])

            c1, c2 = st.columns([3, 1])
            with c1: st.success("**D8 - Completion / Team Closure**")
            with c2: st.caption(report.get("d8_date", "") if report.get("d8_date") else "")
            st.write(report.get("d8_team", "—"))
            if report.get("d8_release"):
                st.caption(f"Formal release: {report.get('d8_release', '')}")

            st.markdown("---")
            st.markdown("**Download Report**")
            dl1, dl2 = st.columns(2)
            with dl1:
                excel_bytes = create_8d_excel(report)
                if excel_bytes:
                    st.download_button("📥 Download Excel", data=excel_bytes, file_name="8D_Report.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key="dl_excel")
                else:
                    st.caption("Install openpyxl: pip install openpyxl")
            with dl2:
                pdf_bytes = create_8d_pdf(report)
                if pdf_bytes:
                    st.download_button("📥 Download PDF", data=pdf_bytes, file_name="8D_Report.pdf",
                        mime="application/pdf", key="dl_pdf")
                else:
                    st.caption("Install reportlab: pip install reportlab")