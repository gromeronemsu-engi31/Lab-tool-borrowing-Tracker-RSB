import streamlit as st
import pandas as pd
from datetime import date, datetime

# =====================================================
# SETTINGS AND SAMPLE DATA
# =====================================================
st.set_page_config(page_title="Lab Tool Borrowing Tracker", page_icon="🔧", layout="wide")

COLUMNS = ["Tool ID", "Tool Name", "Status", "Borrower", "Student ID", "Date Borrowed", "Remarks"]
STATUSES = ["Available", "Borrowed", "Damaged"]

SAMPLE_TOOLS = [
    ["T-001", "Vernier Caliper", "Available", "", "", "", ""],
    ["T-002", "Micrometer", "Available", "", "", "", ""],
    ["T-003", "Digital Multimeter", "Borrowed", "Juan Dela Cruz", "2024-0001", "2026-12-07", ""],
    ["T-004", "Torque Wrench", "Available", "", "", "", ""],
    ["T-005", "Oscilloscope", "Damaged", "", "", "", "Screen cracked"],
    ["T-006", "Bench Vise", "Available", "", "", "", ""],
]


# =====================================================
# DATA HANDLING (st.session_state keeps records while the app is open)
# =====================================================
def init_state():
    """Create the tool table and history list the first time the app runs."""
    if "tools" not in st.session_state:
        st.session_state.tools = pd.DataFrame(SAMPLE_TOOLS, columns=COLUMNS)
    if "history" not in st.session_state:
        st.session_state.history = []


def log_action(action, tool_id, person=""):
    """Add one line to the history list."""
    st.session_state.history.append({
        "Time": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "Action": action,
        "Tool ID": tool_id,
        "Person": person,
    })


# =====================================================
# LOGIC FUNCTIONS (Logic and Core Programmer part)
# =====================================================
def safe_percent(part, total):
    """Percentage that never divides by zero."""
    if total == 0:
        return 0.0
    return round(part / total * 100, 1)


def count_status(df):
    """Count how many tools are in each status. Returns a dictionary."""
    counts = {}
    for status in STATUSES:          # loop through the three statuses
        counts[status] = int((df["Status"] == status).sum())
    return counts


def filter_tools(df, search_text, status_choice):
    """Filter the table by search text and by status."""
    result = df
    if status_choice != "All":
        result = result[result["Status"] == status_choice]
    search_text = search_text.strip().lower()
    if search_text != "":
        # keep a row if the text appears in the tool name, ID, or borrower
        mask = (
            result["Tool Name"].str.lower().str.contains(search_text, regex=False)
            | result["Tool ID"].str.lower().str.contains(search_text, regex=False)
            | result["Borrower"].str.lower().str.contains(search_text, regex=False)
        )
        result = result[mask]
    return result


def options_for(status):
    """Return {label: tool_id} for all tools with the given status."""
    df = st.session_state.tools
    subset = df[df["Status"] == status]
    options = {}
    for _, row in subset.iterrows():
        options[f"{row['Tool ID']} - {row['Tool Name']}"] = row["Tool ID"]
    return options


def add_tool(tool_id, tool_name):
    """Add a new tool. Returns (success, message)."""
    tool_id = tool_id.strip().upper()
    tool_name = tool_name.strip()
    if tool_id == "" or tool_name == "":
        return False, "Tool ID and Tool Name cannot be blank."
    if tool_id in st.session_state.tools["Tool ID"].values:
        return False, f"Tool ID {tool_id} already exists."
    new_row = pd.DataFrame([[tool_id, tool_name, "Available", "", "", "", ""]], columns=COLUMNS)
    st.session_state.tools = pd.concat([st.session_state.tools, new_row], ignore_index=True)
    log_action("Added tool", tool_id)
    return True, f"{tool_name} ({tool_id}) was added."


def borrow_tool(tool_id, borrower, student_id):
    """Mark a tool as Borrowed. Returns (success, message)."""
    borrower = borrower.strip()
    student_id = student_id.strip()
    if borrower == "" or student_id == "":
        return False, "Borrower name and Student ID cannot be blank."
    df = st.session_state.tools
    i = df.index[df["Tool ID"] == tool_id][0]
    if df.at[i, "Status"] != "Available":
        return False, "This tool is not available."
    df.at[i, "Status"] = "Borrowed"
    df.at[i, "Borrower"] = borrower
    df.at[i, "Student ID"] = student_id
    df.at[i, "Date Borrowed"] = str(date.today())
    df.at[i, "Remarks"] = ""
    log_action("Borrowed", tool_id, borrower)
    return True, f"{tool_id} was borrowed by {borrower}."


def return_tool(tool_id, is_damaged, remarks):
    """Return a borrowed tool. It becomes Available, or Damaged if broken."""
    df = st.session_state.tools
    i = df.index[df["Tool ID"] == tool_id][0]
    if df.at[i, "Status"] != "Borrowed":
        return False, "This tool is not currently borrowed."
    person = df.at[i, "Borrower"]
    if is_damaged:
        if remarks.strip() == "":
            return False, "Please describe the damage in the remarks."
        df.at[i, "Status"] = "Damaged"
        df.at[i, "Remarks"] = remarks.strip()
        action = "Returned (damaged)"
    else:
        df.at[i, "Status"] = "Available"
        df.at[i, "Remarks"] = ""
        action = "Returned"
    df.at[i, "Borrower"] = ""
    df.at[i, "Student ID"] = ""
    df.at[i, "Date Borrowed"] = ""
    log_action(action, tool_id, person)
    return True, f"{tool_id} was returned."


def repair_tool(tool_id):
    """Mark a damaged tool as repaired (Available again)."""
    df = st.session_state.tools
    i = df.index[df["Tool ID"] == tool_id][0]
    df.at[i, "Status"] = "Available"
    df.at[i, "Remarks"] = ""
    log_action("Repaired", tool_id)
    return True, f"{tool_id} is available again."


def show_result(result):
    """Show a success or error box."""
    success, message = result
    if success:
        st.session_state.msg = message
        st.rerun()
    else:
        st.error(message)


# =====================================================
# APP START
# =====================================================
init_state()
st.title("🔧 Engineering Lab Tool Borrowing Tracker")
st.caption("BES 212 Final Project - Python + Streamlit")

tab_dash, tab_manage, tab_records, tab_about = st.tabs(
    ["📊 Dashboard", "🔄 Borrow / Return", "📋 Records", "👥 About Team"]
)

# =====================================================
# TAB 1: DASHBOARD (UI/UX and Layout Lead part)
# =====================================================
with tab_dash:
    df = st.session_state.tools
    counts = count_status(df)
    total = len(df)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Tools", total)
    c2.metric("Available", counts["Available"], f"{safe_percent(counts['Available'], total)}% of all tools", delta_color="off")
    c3.metric("Borrowed", counts["Borrowed"])
    c4.metric("Damaged", counts["Damaged"])

    st.subheader("Tools per Status")
    chart_df = pd.DataFrame({"Status": list(counts.keys()), "Count": list(counts.values())})
    st.bar_chart(chart_df.set_index("Status"))

    st.subheader("Currently Borrowed Tools")
    borrowed = df[df["Status"] == "Borrowed"]
    if borrowed.empty:
        st.info("No tools are borrowed right now.")
    else:
        st.dataframe(
            borrowed[["Tool ID", "Tool Name", "Borrower", "Student ID", "Date Borrowed"]],
            use_container_width=True, hide_index=True,
        )

# =====================================================
# TAB 2: BORROW / RETURN (Logic and Core Programmer part)
# =====================================================
with tab_manage:
    if "msg" in st.session_state:
        st.success(st.session_state.pop("msg"))
    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("Borrow a Tool")
        available = options_for("Available")
        if not available:
            st.info("No tools are available to borrow.")
        else:
            with st.form("borrow_form", clear_on_submit=True):
                choice = st.selectbox("Tool", list(available.keys()))
                borrower = st.text_input("Borrower name")
                student_id = st.text_input("Student ID")
                if st.form_submit_button("Borrow"):
                    show_result(borrow_tool(available[choice], borrower, student_id))

        st.subheader("Add a New Tool")
        with st.form("add_form", clear_on_submit=True):
            new_id = st.text_input("Tool ID (example: T-007)")
            new_name = st.text_input("Tool name")
            if st.form_submit_button("Add tool"):
                show_result(add_tool(new_id, new_name))

    with col_right:
        st.subheader("Return a Tool")
        borrowed_opts = options_for("Borrowed")
        if not borrowed_opts:
            st.info("No tools are currently borrowed.")
        else:
            with st.form("return_form", clear_on_submit=True):
                choice = st.selectbox("Tool", list(borrowed_opts.keys()))
                damaged = st.checkbox("Tool is damaged")
                remarks = st.text_input("Damage remarks (required if damaged)")
                if st.form_submit_button("Return"):
                    show_result(return_tool(borrowed_opts[choice], damaged, remarks))

        st.subheader("Repair a Damaged Tool")
        damaged_opts = options_for("Damaged")
        if not damaged_opts:
            st.info("No damaged tools.")
        else:
            with st.form("repair_form"):
                choice = st.selectbox("Damaged tool", list(damaged_opts.keys()))
                if st.form_submit_button("Mark as repaired"):
                    show_result(repair_tool(damaged_opts[choice]))

    st.caption("After you press a button, open the Dashboard or Records tab to see the updated data.")

# =====================================================
# TAB 3: RECORDS (Data, Deployment and QA Lead part)
# =====================================================
with tab_records:
    st.subheader("Search and Filter")
    s1, s2 = st.columns([2, 1])
    search_text = s1.text_input("Search by tool name, ID, or borrower")
    status_choice = s2.selectbox("Status", ["All"] + STATUSES)

    filtered = filter_tools(st.session_state.tools, search_text, status_choice)
    st.write(f"Showing {len(filtered)} of {len(st.session_state.tools)} tools")
    st.dataframe(filtered, use_container_width=True, hide_index=True)

    st.subheader("Export / Import")
    csv_data = st.session_state.tools.to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Download tools CSV", csv_data, "tools_records.csv", "text/csv")

    uploaded = st.file_uploader("Upload a saved tools CSV to reload records", type="csv")
    if uploaded is not None:
        try:
            new_df = pd.read_csv(uploaded).fillna("")
        except Exception:
            st.error("The file could not be read. Please upload a valid CSV.")
        else:
            if not set(COLUMNS).issubset(new_df.columns):
                st.error("The CSV does not have the correct columns.")
            elif new_df["Tool ID"].duplicated().any():
                st.error("The CSV has duplicate Tool IDs.")
            else:
                if st.button("Load these records"):
                    st.session_state.tools = new_df[COLUMNS].astype(str).reset_index(drop=True)
                    st.success("Records loaded.")

    st.subheader("Activity History")
    if len(st.session_state.history) == 0:
        st.info("No activity yet.")
    else:
        history_df = pd.DataFrame(st.session_state.history).iloc[::-1]
        st.dataframe(history_df, use_container_width=True, hide_index=True)
        st.download_button("⬇️ Download history CSV", history_df.to_csv(index=False).encode("utf-8"),
                           "history.csv", "text/csv")

# =====================================================
# TAB 4: ABOUT TEAM
# =====================================================
with tab_about:
    st.subheader("About This System")
    st.write(
        "This system tracks the tools and instruments of the engineering laboratory. "
        "It records who borrowed a tool, when it was borrowed, and whether it is "
        "Available, Borrowed, or Damaged, maong euli ang gamit paghuman ayaw gubaa palihog."
    )
    st.subheader("Among grupo")
    st.write("**UI/UX & Layout Lead:** Dave Budionganon")
    st.write("**Logic & Core Programmer:** Gerald Romero")
    st.write("**Data, Deployment & QA Lead:** Matthew Miguel Sugian")
    st.caption("BES 212 - Computer Fundamentals and Programming")
