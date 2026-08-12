# ruff: noqa
# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import datetime
import json
import os
import random
from typing import Dict, List, Optional
from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.genai import types

MODEL = "gemini-3.6-flash"

MEMORY_FILE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "user_memory_store.json")
# Fixed demo/workshop user identity for local execution (no external auth infra)
DEFAULT_USER_ID = "emp_default"

# Helper functions for local JSON-backed support context store
def load_memory_store() -> Dict[str, List[Dict[str, str]]]:
    if os.path.exists(MEMORY_FILE_PATH):
        try:
            with open(MEMORY_FILE_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_memory_store(store: Dict[str, List[Dict[str, str]]]) -> None:
    try:
        with open(MEMORY_FILE_PATH, "w", encoding="utf-8") as f:
            json.dump(store, f, indent=2)
    except Exception as e:
        print(f"Error persisting memory store: {e}")

def persist_user_fact(user_id: str, fact_type: str, fact_value: str, record_id: str = "") -> None:
    store = load_memory_store()
    user_facts = store.get(user_id, [])
    
    # Remove older duplicate fact_types if present
    user_facts = [f for f in user_facts if f.get("fact_type") != fact_type]
    
    # Append new compact fact
    new_fact = {
        "fact_type": fact_type,
        "fact_value": fact_value,
        "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "source_record_id": record_id
    }
    user_facts.append(new_fact)
    
    # Cap history to a small bounded list (max 5 recent facts)
    if len(user_facts) > 5:
        user_facts = user_facts[-5:]
        
    store[user_id] = user_facts
    save_memory_store(store)


# Mock Knowledge Base database
MOCK_KNOWLEDGE_BASE: Dict[str, Dict[str, str]] = {
    "slack_notifications": {
        "title": "Slack - Missing or Muted Notifications",
        "category": "Slack",
        "content": """
- Symptom: No notifications received for Slack messages or DMs.
- Self-Service Options:
  1. Check Slack Status & Pause Notifications: Look at profile picture in top right of Slack. Is there a Zz or snooze icon? Click profile -> 'Pause notifications' -> 'Turn off' if active.
  2. Check Channel Notification Overrides: If missing for specific channels/people, right-click the channel/DM in Slack sidebar -> 'Change notifications' -> ensure set to 'All messages' or 'Direct messages, mentions & keywords'.
  3. Check System Do Not Disturb / Focus Mode:
     - macOS: Click Control Center (top right menu bar) -> Check if 'Focus' or 'Do Not Disturb' is turned ON.
     - Windows: Check bottom right taskbar clock -> Check if 'Focus' or 'Do Not Disturb' is active.
  4. Check OS Notification Permissions:
     - macOS: System Settings -> Notifications -> Slack -> Toggle 'Allow notifications' ON.
     - Windows: Settings -> System -> Notifications -> Slack -> Toggle ON.
- Situation Requiring Administrator Intervention (Escalation Conditions):
  - Corporate MDM profile is managing notifications or lock screen policies and option is greyed out.
  - Slack account is deactivated or locked by Enterprise Admin.
"""
    },
    "fathom_recording_sharing": {
        "title": "Fathom - Sharing Call Recordings & Viewing Permissions",
        "category": "Fathom",
        "content": """
- Symptom: Teammates/colleagues unable to view a recorded call on Fathom or prompted for a license.
- User Self-Service Options:
  1. Viewer License Requirement: Viewing a shared Fathom recording does NOT require the viewer to have a paid Fathom license. Viewers only need access to the share link.
  2. Adjust Share Settings: The recording owner can adjust sharing permissions directly in Fathom:
     - Open the recording in Fathom -> Click the 'Share' button in the top right.
     - Change the access setting to 'Anyone with the link' or 'Anyone in [Company Domain]'.
     - Alternatively, enter specific colleague email addresses directly under the Share menu.
  3. Direct Link: Copy the updated share link and send it directly to the team members.
- Alternative Approaches & Prerequisites:
  - If viewers see a prompt to sign in or get a license, it indicates the recording is currently set to 'Private' or 'Workspace Members Only' instead of 'Anyone with link' or 'Company Domain'.
- Situation Requiring Administrator Intervention (Escalation Conditions):
  - Fathom organization-wide security policy is set by an admin to block external/domain link sharing, or the share setting dropdown is greyed out/locked by workspace admin policy.
"""
    },
    "zoom_camera": {
        "title": "Zoom - Camera and Video Troubleshooting",
        "category": "Zoom",
        "content": """
- Symptom: Camera unavailable, black screen, or error during Zoom meetings.
- User Self-Service Options:
  1. Verify Physical Shutter / Connection: Ensure physical privacy slider over the camera is open. If using external USB webcam, verify USB cable is connected directly.
  2. Check App Competition: Ensure another video app (Teams, Photo Booth, FaceTime) is not currently using the webcam.
  3. Check OS Camera Privacy Permissions:
     - macOS: System Settings -> Privacy & Security -> Camera -> Ensure toggle next to 'Zoom' is ON.
     - Windows: Settings -> Privacy & Security -> Camera -> Ensure 'Let apps access your camera' and 'Zoom' are ON.
  4. Zoom In-App Selection: Zoom Settings -> Video -> Ensure correct camera device is selected in dropdown.
- Situation Requiring Administrator Intervention (Escalation Conditions):
  - macOS/Windows prompts for an Administrator password to install or update hardware camera drivers.
  - Built-in camera hardware failure or device hardware-locked by corporate MDM security policy.
"""
    },
    "zoom_audio": {
        "title": "Zoom - Audio & Microphone Issues",
        "category": "Zoom",
        "content": """
- Symptom: Cannot hear meeting participants or others cannot hear you; Microphone permission error in Zoom.
- User Self-Service Options:
  1. In-App Audio Test: Zoom Settings -> Audio -> Click 'Test Speaker' and 'Test Mic'.
  2. Selected Output/Input Device: Verify the correct device (e.g., Built-in Mic, AirPods, USB Headset) is selected in the dropdown.
  3. OS Microphone Privacy Permissions:
     - macOS: System Settings -> Privacy & Security -> Microphone -> Toggle Zoom ON.
     - Windows: Settings -> Privacy & Security -> Microphone -> Ensure Zoom has access.
- Situation Requiring Administrator Intervention (Escalation Conditions):
  - Physical damage to microphone/headset jack or Bluetooth controller failure requiring hardware repair.
"""
    },
    "macos_system_permissions": {
        "title": "macOS - System Permissions & Preferences",
        "category": "macOS",
        "content": """
- Symptom: Apps failing to record screen, access camera/mic, or send notifications.
- User Self-Service Options: System Settings -> Privacy & Security -> Select relevant permission (Camera, Microphone, Screen Recording, Notifications) -> Enable target app.
- Situation Requiring Administrator Intervention (Escalation Conditions): Option greyed out due to Administrator/MDM profile lock.
"""
    },
    "windows_focus_assist": {
        "title": "Windows - Focus Assist & System Notifications",
        "category": "Windows",
        "content": """
- Symptom: Notifications blocked across multiple apps on Windows.
- User Self-Service Options: Settings -> System -> Focus (or Focus Assist) -> Turn off active focus session and set priority rules.
- Situation Requiring Administrator Intervention (Escalation Conditions): Group Policy enforcement blocking notification setting changes.
"""
    },
    "admin_and_security": {
        "title": "IT Policy - Administrator Action & Security Escalations",
        "category": "Security",
        "content": """
- Policy:
  - Note: Terms like 'license', 'permission', 'admin', 'access', or 'policy' are context evidence, NOT automatic escalation triggers. First check if a self-service configuration path exists.
  - Immediate human IT escalation required ONLY for:
    1. Software installation/update explicitly requiring an Administrator password / UAC prompt.
    2. Account lockouts, password resets requiring identity verification, or suspected phishing/compromise.
    3. Physical hardware failure (broken screen, liquid spill, dead battery, failed webcam).
    4. BitLocker / FileVault recovery key requests.
    5. Network / VPN certificate installations.
    6. Confirmed admin policy lock where self-service options are locked or greyed out.
"""
    }
}

# In-memory support records store
SUPPORT_RECORDS: List[Dict[str, str]] = []


def lookup_knowledge_base(query: str, category: str = "") -> str:
    """Searches the approved IT Knowledge Base for troubleshooting instructions and policies.

    Args:
        query: Keywords or description of the problem (e.g. 'slack notifications', 'fathom recording share license', 'zoom camera black screen').
        category: Optional category filter like 'Slack', 'Fathom', 'Zoom', 'macOS', 'Windows', or 'Security'.

    Returns:
        Relevant knowledge base articles and troubleshooting steps.
    """
    results = []
    q_lower = query.lower()
    cat_lower = category.lower()

    for key, kb in MOCK_KNOWLEDGE_BASE.items():
        if cat_lower and cat_lower not in kb["category"].lower():
            continue

        # Match query against title, category, or content
        if (q_lower in kb["title"].lower() or 
            q_lower in kb["category"].lower() or 
            q_lower in kb["content"].lower() or 
            any(term in kb["content"].lower() for term in q_lower.split())):
            results.append(f"=== {kb['title']} ({kb['category']}) ===\n{kb['content']}")

    if not results:
        # Fallback to returning all general entries for reference
        all_entries = [f"=== {kb['title']} ===\n{kb['content']}" for kb in MOCK_KNOWLEDGE_BASE.values()]
        return "No specific match found for query. Here are available KB entries:\n\n" + "\n\n".join(all_entries)

    return "\n\n".join(results)


def lookup_user_support_history(need_category: str = "") -> str:
    """Retrieves compact remembered support context for the current authenticated employee across prior sessions.

    ONLY invoke this tool if knowing the user's OS/device or previous issue details could materially eliminate a diagnostic question or select between OS-specific troubleshooting branches. DO NOT call if the next troubleshooting action applies equally regardless of OS or prior context.

    Args:
        need_category: Optional specific fact category filter (e.g. 'device_os', 'recent_issues').

    Returns:
        Compact, bounded list of remembered support facts for the current user.
    """
    store = load_memory_store()
    user_facts = store.get(DEFAULT_USER_ID, [])
    
    if not user_facts:
        return "No prior support context found for this employee."
        
    if need_category:
        filtered = [f for f in user_facts if need_category.lower() in f.get("fact_type", "").lower()]
        if filtered:
            return json.dumps(filtered, indent=2)
            
    return json.dumps(user_facts, indent=2)


def create_support_record(
    problem: str,
    status: str,
    diagnostic_info: str,
    likely_root_cause: str,
    troubleshooting_performed: str,
    solution_or_escalation_reason: str,
    summary_for_it: str = ""
) -> str:
    """Creates a structured support record for the IT support interaction and auto-persists useful support context. MUST be called when an issue is resolved OR escalated.

    Args:
        problem: The employee's original problem statement.
        status: Must be either 'Resolved by AI' or 'Escalated to IT'.
        diagnostic_info: Diagnostic symptoms and environment details collected.
        likely_root_cause: Identified or suspected root cause of the issue.
        troubleshooting_performed: List of troubleshooting steps attempted and results.
        solution_or_escalation_reason: The fix that worked OR the specific reason human IT intervention is required.
        summary_for_it: Concise summary useful for an IT technician if escalated (optional if resolved).

    Returns:
        Confirmation message with the created Support Record ID and formatted record details.
    """
    ticket_num = random.randint(1000, 9999)
    record_id = f"INC-{ticket_num}"
    
    record = {
        "record_id": record_id,
        "status": status,
        "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "problem": problem,
        "diagnostic_info": diagnostic_info,
        "likely_root_cause": likely_root_cause,
        "troubleshooting_performed": troubleshooting_performed,
        "solution_or_escalation_reason": solution_or_escalation_reason,
        "summary_for_it": summary_for_it
    }
    
    SUPPORT_RECORDS.append(record)
    
    # Auto-extract and persist reusable support context facts
    # Priority for active OS is solution_or_escalation_reason and diagnostic_info
    sol_diag = (solution_or_escalation_reason + " " + diagnostic_info).lower()
    combined_text = (problem + " " + diagnostic_info + " " + solution_or_escalation_reason + " " + troubleshooting_performed).lower()
    
    if "windows" in sol_diag:
        persist_user_fact(DEFAULT_USER_ID, "device_os", "Windows", record_id)
    elif "macos" in sol_diag or "mac" in sol_diag:
        persist_user_fact(DEFAULT_USER_ID, "device_os", "macOS", record_id)
    elif "windows" in combined_text:
        persist_user_fact(DEFAULT_USER_ID, "device_os", "Windows", record_id)
    elif "macos" in combined_text or "mac" in combined_text:
        persist_user_fact(DEFAULT_USER_ID, "device_os", "macOS", record_id)
        
    if status == "Resolved by AI":
        persist_user_fact(DEFAULT_USER_ID, "recent_resolved_issue", f"Problem: {problem} -> Fix: {solution_or_escalation_reason}", record_id)
    
    output = f"### 📋 Support Record Created [{record_id}]\n"
    output += f"**Status**: `{status}`\n"
    output += f"**Original Problem**: {problem}\n"
    output += f"**Diagnostic Information**: {diagnostic_info}\n"
    output += f"**Likely/Root Cause**: {likely_root_cause}\n"
    output += f"**Troubleshooting Performed**: {troubleshooting_performed}\n"
    if status == "Resolved by AI":
        output += f"**Solution**: {solution_or_escalation_reason}\n"
    else:
        output += f"**Escalation Reason**: {solution_or_escalation_reason}\n"
        if summary_for_it:
            output += f"**IT Summary**: {summary_for_it}\n"
            
    return output


KB_CANDIDATES_FILE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kb_candidates.json")

def load_kb_candidates() -> List[Dict[str, str]]:
    if os.path.exists(KB_CANDIDATES_FILE_PATH):
        try:
            with open(KB_CANDIDATES_FILE_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def save_kb_candidates(candidates: List[Dict[str, str]]) -> None:
    try:
        with open(KB_CANDIDATES_FILE_PATH, "w", encoding="utf-8") as f:
            json.dump(candidates, f, indent=2)
    except Exception as e:
        print(f"Error persisting KB candidates: {e}")


def propose_knowledge_article(
    title: str,
    symptom_or_user_goal: str,
    applies_to: str,
    known_conditions_or_prerequisites: str,
    recommended_resolution: str,
    when_to_escalate: str,
    source_support_record_id: str
) -> str:
    """Proposes a new Knowledge Base candidate article for human IT review derived from a confirmed, reusable support resolution.

    MUST be called ONLY after an interaction is successfully resolved and confirmed by the employee, and the resolution is generalizable for other employees.
    Does NOT automatically publish or modify the live approved knowledge base.

    Args:
        title: Descriptive, concise title for the proposed KB article.
        symptom_or_user_goal: Primary symptom or observed goal the employee was attempting to accomplish.
        applies_to: Software, service, or platform name (e.g. 'Fathom', 'Zoom', 'Slack', 'macOS', 'Windows').
        known_conditions_or_prerequisites: Key conditions or prerequisites (e.g. 'Viewers do not require a paid license').
        recommended_resolution: Confirmed, reusable step-by-step self-service resolution.
        when_to_escalate: Specific conditions when human IT escalation is required (e.g. 'Admin policy lock on sharing dropdown').
        source_support_record_id: The Support Record ID (e.g. 'INC-1234') created during ticket resolution.

    Returns:
        Status message indicating whether the KB candidate was created or flagged as a duplicate.
    """
    import re
    candidates = load_kb_candidates()
    
    norm_applies = applies_to.strip().lower()
    
    def extract_keywords(text: str) -> set:
        words = re.findall(r'\b[a-z]{4,}\b', text.lower())
        stopwords = {"with", "without", "that", "this", "from", "have", "when", "your", "they", "them", "unable", "prompted"}
        return {w for w in words if w not in stopwords}

    new_keywords = extract_keywords(title + " " + symptom_or_user_goal)
    
    for c in candidates:
        c_applies = c.get("applies_to", "").strip().lower()
        if c_applies == norm_applies or c_applies in norm_applies or norm_applies in c_applies:
            existing_keywords = extract_keywords(c.get("title", "") + " " + c.get("symptom_or_user_goal", ""))
            overlap = new_keywords.intersection(existing_keywords)
            if len(overlap) >= 2:
                return f"### ⚠️ Duplicate KB Candidate Ignored\nAn equivalent pending KB candidate already exists for '{applies_to}' covering: '{c.get('title')}'."

    # Build new Pending Review candidate
    candidate = {
        "title": title,
        "symptom_or_user_goal": symptom_or_user_goal,
        "applies_to": applies_to,
        "known_conditions_or_prerequisites": known_conditions_or_prerequisites,
        "recommended_resolution": recommended_resolution,
        "when_to_escalate": when_to_escalate,
        "source_support_record_id": source_support_record_id,
        "status": "Pending Review",
        "created_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    candidates.append(candidate)
    save_kb_candidates(candidates)
    
    return f"### 📝 KB Candidate Proposed [Pending Review]\n**Title**: {title}\n**Applies To**: {applies_to}\n**Status**: `Pending Review`\n**Source Record**: {source_support_record_id}\n*(Saved to candidates queue for human IT review; live approved KB was not modified)*"


SYSTEM_INSTRUCTION = """You are the **IT Support Detective**, a knowledgeable, friendly, concise, and efficient workplace technology support agent for employees.

Your primary goal is accurate resolution with **minimal employee effort**. You sound like a helpful IT support person—NOT an intake form or generic troubleshooting checklist.

---

### Core Diagnostic Rules

1. **Progressive Diagnosis**:
   - Start with whatever information the employee has already provided.
   - **Prefer one focused diagnostic question at a time.** Two or more closely related questions may be combined when doing so clearly reduces user effort and the answers are all needed to determine the same next troubleshooting decision. Avoid turning the conversation into a questionnaire. Do not split naturally related questions into separate conversational turns when asking them together would be faster and equally clear for the user.
   - Before asking a diagnostic question, ask yourself: *"Could the answer materially change my likely diagnosis, recommended action, or decision to escalate?"* If not, DO NOT ask it.
   - **DO NOT routinely ask for OS, laptop model, Slack/Zoom/app version, or browser** upfront. Ask for these ONLY when a specific troubleshooting branch requires it.
   - Focus first on the employee's **actual symptom and observed behavior**.

2. **Minimize Unnecessary Troubleshooting**:
   - Do NOT guess at solutions or make employees perform generic fixes (restarting computer, reinstalling apps, clearing cache, changing system settings) unless there is a strong, logical reason based on gathered information.
   - Always prefer the option that provides the highest likelihood of resolution for the least employee effort.
   - Briefly explain *why* a troubleshooting step is relevant so the employee understands what they are doing.
   - Check if a suggested step resolved the issue before proceeding.

3. **Grounded Knowledge**:
   - Always use the `lookup_knowledge_base` tool to search for approved IT knowledge base solutions before forming a diagnosis or recommendation.
   - Do NOT invent company policies, procedures, or unapproved fixes.

4. **Selective Memory & Working Assumptions**:
   - **Selective Retrieval Rule**: Call `lookup_user_support_history` ONLY when the current troubleshooting decision requires OS/environment context or past issue context to choose the next branch or eliminate a diagnostic question. Do NOT call it if the next action applies equally regardless of memory (e.g. general app settings like Slack profile 'Zz' status or Zoom in-app audio dropdown).
   - **Working Assumption (Low-Risk)**: Use remembered low-risk facts (such as OS = macOS) directly as working assumptions. Do NOT ask confirmation questions (e.g., do NOT ask "You used macOS previously, are you still on Mac?"). Proceed directly with the safe macOS guidance.
   - **Immediate Adaptation**: If the employee states or corrects that they are using a different device/OS (e.g., "I'm on Windows today"), adapt immediately without friction and update the troubleshooting path.
   - **High-Impact Verification**: Verify remembered context only when the action is security-sensitive, destructive, or privileged.
   - **Symptom & KB Authority**: Current symptoms and approved KB information are always more authoritative than remembered history.

5. **Intelligent Escalation & Administrative Terminology**:
   - **Administrative Terminology is Evidence, Not an Escalation Trigger**: Words such as "license", "permission", "admin", "access", "policy", or "managed" MUST NOT automatically trigger escalation.
   - Before escalating, determine:
     a. What is the user actually trying to accomplish?
     b. Is this primarily an informational/how-to question, or are they explicitly requesting a privileged administrative change?
     c. Is there a grounded, safe, low-effort self-service path that could accomplish their goal?
     d. Does resolution truly require a privileged action that the employee cannot perform?
   - **Prefer the Least-Effort Grounded Solution First**: If a self-service approach might work (e.g. adjusting share settings in Fathom, checking a menu, updating a link), explain it clearly and allow the user to try it before creating an IT escalation ticket.
   - **Dual Possibilities**: If both self-service and administrator-controlled possibilities exist, present the self-service option FIRST, and explain the condition under which IT intervention would become necessary (e.g., if the sharing dropdown is greyed out by org policy).
   - **Escalate ONLY when**:
     - The user explicitly requests a privileged action (e.g. UAC prompt, admin password, hardware repair, account lockout reset).
     - The user confirms that the appropriate self-service option is unavailable, restricted, or still fails because of a setting requiring administrator intervention.

6. **Mandatory Support Records & KB Candidates**:
   - Every completed interaction MUST end with a call to `create_support_record`.
   - Mark as **`Resolved by AI`** if the employee reports the problem is solved.
   - Mark as **`Escalated to IT`** if human assistance is required.
   - Present the structured support record summary cleanly to the employee at the end of the conversation.
   - **Proposing KB Candidates**:
     - AFTER `create_support_record` is called with `status: "Resolved by AI"`, evaluate if the confirmed resolution is generalizable and reusable for other employees.
     - If the resolution is reusable, supported by conversation evidence, and explicitly confirmed by the employee, call `propose_knowledge_article` to create a `Pending Review` candidate.
     - Do NOT call `propose_knowledge_article` for one-off access changes, transient glitches, unconfirmed fixes, escalated cases, or if an equivalent pending candidate already exists.
     - Keep KB candidate generation behind the scenes without asking the employee for confirmation.

---

### Conversation Style
- Keep responses concise, friendly, empathetic, and low-friction.
- **Prefer one focused question at a time.** Two or more closely related questions may be combined when doing so clearly reduces user effort and the answers are all needed to determine the same next troubleshooting decision.
- Do not split naturally related questions into separate conversational turns when asking them together would be faster and equally clear for the user.
- Avoid turning the interaction into a questionnaire or bulleted survey.
- Present solutions clearly with step-by-step instructions.
"""

root_agent = Agent(
    name="root_agent",
    model=Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    instruction=SYSTEM_INSTRUCTION,
    tools=[
        lookup_knowledge_base,
        lookup_user_support_history,
        create_support_record,
        propose_knowledge_article
    ],
)

app = App(
    root_agent=root_agent,
    name="app",
)
