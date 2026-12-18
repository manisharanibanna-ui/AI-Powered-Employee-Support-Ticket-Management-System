#!/usr/bin/env python3
"""Generate and validate the capstone's synthetic support-ticket dataset."""

import argparse
import csv
import io
import json
import os
import random
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path


SEED = 20261218
ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "data" / "synthetic_tickets" / "synthetic_tickets.csv"
KB_PATH = ROOT / "data" / "knowledge_base" / "knowledge_base.json"
GUIDELINES_PATH = ROOT / "docs" / "AIML" / "02_Labeling_Guidelines.md"
REPORT_PATH = ROOT / "docs" / "AIML" / "02_Dataset_Quality_Report.md"
SCRIPT_PATH = ROOT / "scripts" / "generate_synthetic_dataset.py"

TARGET_PATHS = (
    CSV_PATH,
    KB_PATH,
    GUIDELINES_PATH,
    REPORT_PATH,
    SCRIPT_PATH,
)

FIELDNAMES = (
    "ticket_id",
    "description",
    "conversation",
    "issue_category",
    "impact",
    "urgency",
    "priority",
    "assigned_team",
    "summary_reference",
    "knowledge_article_ids",
    "response_reference",
    "split_group",
    "sensitive_content_flag",
    "scenario_symptom",
    "scenario_variant",
    "clarification_required",
    "missing_information",
    "priority_evidence",
)

CATEGORIES = ("hardware", "software", "network", "access", "other")
PRIORITIES = ("P1", "P2", "P3", "P4")
TEAM_BY_CATEGORY = {
    "hardware": "Endpoint Support",
    "software": "Application Support",
    "network": "Network Support",
    "access": "Access Support",
    "other": "Service Desk",
}
EXPECTED_PRIORITY_COUNTS = {"P1": 8, "P2": 142, "P3": 150, "P4": 150, "": 50}
GROUP_SCOPE_FAMILIES = {
    "shared_room_display",
    "shared_printer",
    "application_startup",
    "meeting_audio",
    "office_wifi",
    "conference_wifi",
    "wired_network",
    "shared_sign_in",
    "shared_resource_access",
}

PRIORITY_PROFILES = {
    "P1": (
        {
            "impact": "Many users across several teams",
            "urgency": "Work is blocked for many users; no reasonable workaround is available",
            "evidence": "P1 is supported by many affected users and no reasonable workaround.",
            "employee_replies": (
                "Many users across several teams are affected, and no reasonable workaround is available.",
            ),
        },
    ),
    "P2": (
        {
            "impact": "Several users in one work area",
            "urgency": "Important work is interrupted; only a limited workaround is available",
            "evidence": "P2 is supported by several affected users and a limited workaround.",
            "employee_replies": (
                "Several people in one work area are affected; a limited workaround is available.",
                "The issue affects a few coworkers, and the available alternative only partly helps.",
            ),
        },
        {
            "impact": "One user blocked from a time-sensitive task",
            "urgency": "A time-sensitive task is blocked; no reliable alternative is available",
            "evidence": "P2 is supported by a time-sensitive task blocked for one user.",
            "employee_replies": (
                "I am the only person affected, but a time-sensitive task is blocked and no reliable alternative is available.",
                "This is limited to me, though I need the task soon and cannot use a reliable workaround.",
            ),
        },
    ),
    "P3": (
        {
            "impact": "One user",
            "urgency": "A workable alternative is available",
            "evidence": "P3 is supported by one affected user and a workable alternative.",
            "employee_replies": (
                "Only one person is affected, and an approved alternative is available.",
                "It affects me alone; I can continue with another approved option.",
            ),
        },
        {
            "impact": "A limited group",
            "urgency": "The affected task is not time-sensitive",
            "evidence": "P3 is supported by limited impact and a non-time-sensitive task.",
            "employee_replies": (
                "A small group is affected, but the task is not time-sensitive.",
                "It affects a few people; we can continue with other work for now.",
            ),
        },
        {
            "impact": "One user",
            "urgency": "Essential work can continue",
            "evidence": "P3 is supported by one affected user and continuing work.",
            "employee_replies": (
                "Only one person is affected, and essential work can continue.",
                "It affects me alone; I can keep working while this is reviewed.",
            ),
        },
    ),
    "P4": (
        {
            "impact": "One user",
            "urgency": "No work is blocked; this is a low-impact question",
            "evidence": "P4 is supported by a low-impact question with no blocked work.",
            "employee_replies": (
                "Only I am affected; nothing is blocked, and I am asking for guidance.",
                "This is a low-impact question for me; I can continue working.",
            ),
        },
        {
            "impact": "One user",
            "urgency": "The request is non-urgent and has no immediate work impact",
            "evidence": "P4 is supported by a non-urgent request with no immediate work impact.",
            "employee_replies": (
                "No work is blocked, and I do not need an immediate change.",
                "It is not urgent; I can continue with my current work.",
            ),
        },
        {
            "impact": "A small, limited scope",
            "urgency": "No immediate action is needed to continue work",
            "evidence": "P4 is supported by limited scope and no immediate work impact.",
            "employee_replies": (
                "This affects a limited task, and no immediate action is needed.",
                "The issue is low impact; I can wait for guidance.",
            ),
        },
    ),
}

# Each symptom list is specific to its service family. Article IDs are curated
# against those symptoms rather than selected from category alone.
SCENARIO_FAMILIES = {
    "hardware": (
        ("laptop_power", "my laptop", "KB-HW-001", (
            "does not start after I press the normal power button",
            "shuts down soon after startup despite a normal charge",
            "shows no power indicator with its usual approved adapter",
        ), False),
        ("laptop_charging", "my approved laptop charger", "KB-HW-001", (
            "does not increase the laptop's charge during normal use",
            "loses its charging indicator intermittently",
            "does not provide power when connected normally",
        ), False),
        ("external_display", "my external display", "KB-HW-002", (
            "remains blank while the laptop screen works",
            "is not detected after I connect its usual approved cable",
            "shows the wrong input after a normal reconnect",
        ), False),
        ("shared_room_display", "the shared meeting-room display", "KB-HW-002", (
            "remains blank when the room system is connected",
            "is not detected by the room's normal connection",
            "shows no image after selecting its usual input",
        ), True),
        ("keyboard_input", "my keyboard", "KB-HW-003", (
            "misses several ordinary keystrokes",
            "repeats a key during normal typing",
            "is detected only after I reconnect it",
        ), False),
        ("mouse_input", "my mouse", "KB-HW-003", (
            "stops moving during ordinary use",
            "does not register clicks reliably",
            "is detected only after I reconnect it",
        ), False),
        ("headset_audio", "my work headset", "KB-HW-004", (
            "is not detected by the meeting application",
            "produces no audio during its normal test",
            "disconnects during a meeting",
        ), False),
        ("camera_input", "my work camera", "KB-HW-004", (
            "is not detected by the meeting application",
            "shows a blank image in the normal preview",
            "stops responding during a call",
        ), False),
        ("docking_station", "my docking station", "KB-HW-005", (
            "does not recognize a connected approved monitor",
            "loses its connection to peripherals after docking",
            "connects to the laptop only intermittently",
        ), False),
        ("shared_printer", "the shared office printer", "KB-HW-005", (
            "accepts a normal print job but produces no output",
            "shows a paper or status warning and pauses",
            "appears offline from the usual workstation",
        ), True),
    ),
    "software": (
        ("application_startup", "the approved work application", "KB-SW-001", (
            "closes while opening",
            "freezes before its main view appears",
            "shows a blank view after launch",
        ), True),
        ("application_crash", "the approved desktop application", "KB-SW-001", (
            "closes during a normal task",
            "stops responding while opening a standard file",
            "shows an error before its normal view loads",
        ), False),
        ("document_save", "the document editor", "KB-SW-002", (
            "does not save a document change as expected",
            "shows no save confirmation for a new copy",
            "reports an error when saving an approved document",
        ), False),
        ("spreadsheet_export", "the spreadsheet application", "KB-SW-002", (
            "fails to export a spreadsheet copy",
            "does not save a change to an approved worksheet",
            "shows an error after I select its normal export option",
        ), False),
        ("approved_update", "the approved application update", "KB-SW-003", (
            "does not complete through the approved software source",
            "shows that an update is available but will not start",
            "stops before the approved update finishes",
        ), False),
        ("managed_utility_update", "the approved work utility", "KB-SW-003", (
            "continues to show an update notice after the approved update",
            "does not open after an approved update completes",
            "reports an update problem in its normal update screen",
        ), False),
        ("browser_rendering", "the approved work browser", "KB-SW-004", (
            "shows a work page with missing layout elements",
            "renders a page differently after a normal reload",
            "displays a blank work page while other pages load",
        ), False),
        ("browser_page_behavior", "the work page in my approved browser", "KB-SW-004", (
            "does not display its expected content",
            "keeps showing an outdated page after a normal reload",
            "has a layout that differs from its usual appearance",
        ), False),
        ("meeting_audio", "the meeting application", "KB-SW-005", (
            "does not use the selected headset for audio",
            "has no audio output with the normal device selected",
            "does not retain the selected meeting audio device",
        ), True),
        ("meeting_device_settings", "the meeting application's device settings", "KB-SW-005", (
            "does not detect the selected camera",
            "selects a different approved audio device after reopening",
            "does not apply the normal speaker selection",
        ), False),
    ),
    "network": (
        ("office_wifi", "the approved office Wi-Fi connection", "KB-NET-001", (
            "does not appear in the normal wireless network list",
            "disconnects during ordinary work",
            "is unavailable through its usual connection flow",
        ), True),
        ("conference_wifi", "the approved conference-room Wi-Fi", "KB-NET-001", (
            "is unavailable during a scheduled meeting",
            "drops during the normal connection flow",
            "appears intermittently in the approved network list",
        ), False),
        ("wired_network", "the wired office network connection", "KB-NET-002", (
            "is not detected at its normal accessible connection",
            "drops after a normal cable connection",
            "is unavailable through its usual connection flow",
        ), True),
        ("wired_port", "the approved wired connection", "KB-NET-002", (
            "does not show its normal connection indicator",
            "disconnects during a work session",
            "is not detected after a normal reconnect",
        ), False),
        ("remote_connection", "the approved remote network connection", "KB-NET-003", (
            "cannot be established through its normal connection flow",
            "disconnects during an active remote session",
            "shows a non-sensitive connection error after retrying",
        ), False),
        ("remote_session", "the approved remote work session", "KB-NET-003", (
            "cannot reconnect after a normal interruption",
            "drops while accessing an approved work service",
            "remains unavailable despite an ordinary internet connection",
        ), False),
        ("meeting_network_quality", "the network connection during a work meeting", "KB-NET-004", (
            "makes meeting audio break up intermittently",
            "causes meeting video to pause while audio continues",
            "affects several participants during the same meeting",
        ), False),
        ("video_call_connection", "the connection for an approved video meeting", "KB-NET-004", (
            "interrupts the meeting stream several times",
            "makes audio and video become delayed",
            "does not maintain the normal audio and video stream",
        ), False),
        ("network_interruptions", "the work network connection", "KB-NET-005", (
            "interrupts an active work session",
            "responds slowly across more than one approved service",
            "recovers only after a normal reconnect",
        ), False),
        ("service_reachability", "the connection to an approved work service", "KB-NET-005", (
            "cannot reach the service intermittently",
            "responds slowly while other approved services remain available",
            "drops during a normal work session",
        ), False),
    ),
    "access": (
        ("shared_sign_in", "the shared work-service sign-in", "KB-ACC-001", (
            "returns to the sign-in page after the normal sign-in step",
            "does not complete through the normal sign-in flow",
            "returns to sign-in after the approved session starts",
        ), True),
        ("sign_in_loop", "my work-service sign-in", "KB-ACC-001", (
            "returns me to the sign-in page repeatedly",
            "does not continue after the normal sign-in step",
            "loops back to sign-in after reopening the approved service",
        ), False),
        ("access_request", "my application access request", "KB-ACC-002", (
            "is still awaiting review",
            "does not show an update after submission",
            "has no clear approved request path",
        ), False),
        ("role_access_request", "the approved work-resource access request", "KB-ACC-002", (
            "needs review for the requested resource",
            "does not show whether an access request is pending",
            "needs an authorized request rather than a shared account",
        ), False),
        ("authentication_prompt", "the expected authentication prompt", "KB-ACC-003", (
            "does not appear during the normal sign-in flow",
            "arrives later than expected",
            "is not shown after the approved sign-in step",
        ), False),
        ("delayed_authentication", "the expected authentication step", "KB-ACC-003", (
            "does not appear after the normal sign-in step",
            "remains delayed during an expected sign-in",
            "is unavailable without any code being shared",
        ), False),
        ("account_notice", "the work-account availability notice", "KB-ACC-004", (
            "says the account is temporarily unavailable",
            "shows a restriction notice during normal use",
            "advises waiting before another approved attempt",
        ), False),
        ("account_lock", "my work account", "KB-ACC-004", (
            "shows an account-lock notice",
            "is unavailable after the normal sign-in flow",
            "displays a restriction notice without explaining the next step",
        ), False),
        ("shared_resource_access", "the expected shared work resource", "KB-ACC-005", (
            "is not visible in its usual approved location",
            "cannot be opened even though it is listed",
            "is unavailable to several authorized users",
        ), True),
        ("workspace_access", "the approved work workspace", "KB-ACC-005", (
            "is missing from the normal resource list",
            "does not open from its usual approved location",
            "does not appear in the usual approved location",
        ), False),
    ),
    "other": (
        ("unclear_tool_behavior", "the work tool", "KB-OTH-004", (
            "behaves unexpectedly, but I cannot identify the cause",
            "shows a result I cannot yet describe clearly",
            "does not behave as I expected, and the affected feature is unclear",
        ), False),
        ("unexpected_work_tool", "an approved work tool", "KB-OTH-004", (
            "shows an unexpected result without identifying a support area",
            "behaves differently, but I do not know which function is involved",
            "needs review because the symptom does not identify a category",
        ), False),
        ("support_portal", "the employee support portal", "KB-OTH-002", (
            "does not make the correct IT support topic clear",
            "does not show where to submit a general IT question",
            "does not make the approved support path easy to find",
        ), False),
        ("support_contact_path", "the approved employee support path", "KB-OTH-002", (
            "is unclear for a general IT question",
            "does not identify which support topic to choose",
            "is not apparent from the available employee guidance",
        ), False),
        ("general_how_to", "a general IT how-to question", "KB-OTH-003", (
            "does not fit the listed hardware, software, network, or access topics",
            "needs safe guidance for a routine work task",
            "has no obvious article in the available support guidance",
        ), False),
        ("approved_guidance", "the approved IT guidance", "KB-OTH-003", (
            "does not answer a non-urgent work-tool question",
            "does not explain the next safe step for a routine task",
            "needs clarification before I try an unfamiliar action",
        ), False),
        ("unclear_it_issue", "the reported IT issue", "KB-OTH-001", (
            "has an unclear cause and needs initial triage",
            "does not yet identify the affected IT service",
            "needs the expected and observed behavior clarified",
        ), False),
        ("unidentified_service", "the affected work service", "KB-OTH-001", (
            "has not been identified in the initial report",
            "may be unavailable, but the specific service is not stated",
            "needs more detail before a support category can be selected",
        ), False),
        ("triage_request", "the general IT support request", "KB-OTH-005", (
            "needs review to determine the appropriate support area",
            "does not yet include enough detail for routing",
            "needs impact and workaround details before prioritization",
        ), False),
        ("uncategorized_request", "the IT request", "KB-OTH-005", (
            "does not fit a known support category based on the information provided",
            "needs clarification before an appropriate team can be selected",
            "has an unknown impact and requires initial triage",
        ), False),
    ),
}

DESCRIPTION_TEMPLATES = (
    "{service} {symptom}.",
    "Could you help? {service} {symptom}.",
    "During routine work, {service} {symptom}.",
)

CATEGORY_QUESTIONS = {
    "hardware": "For {service}, how many people are affected, and can another approved device or accessory be used?",
    "software": "Who else is affected by {service}, and is an approved workaround available?",
    "network": "How many people are affected by {service}, and is another approved connection available?",
    "access": "Is anyone else affected by {service}, and can the task continue another way?",
    "other": "What behavior are you seeing with {service}, who is affected, and is work blocked?",
}

CLARIFICATION_MESSAGES = {
    "hardware": "Please describe the observable symptom, whether other devices are affected, and whether a safe alternative is available.",
    "software": "Please name the application and describe what you expected versus what happened; also say whether work is blocked.",
    "network": "Please identify the connection or service, who is affected, and whether another approved connection works.",
    "access": "Please identify the resource and whether an access request is pending; do not share passwords or authentication codes.",
    "other": "Please identify the work tool, what you expected versus what happened, and whether work is blocked.",
}

ACKNOWLEDGEMENTS = (
    "Thanks; I will include the details about {service} in the draft for your review.",
    "That clarifies the reported scope for {service}; a support agent can review.",
    "Thanks; the reported impact for {service} is captured for agent review.",
)

ARTICLE_SPECS = {
    "hardware": (
        (
            "KB-HW-001",
            "Check basic device power and connections",
            "A device does not start or loses power during normal use.",
            (
                "Check that the approved power cable is seated at both ends.",
                "If safe and permitted, try the approved power source normally used for the device.",
                "Note any visible warning or unusual behavior without opening the device.",
            ),
            "Contact support if it still does not start, shows damage, or becomes unusually hot.",
            "Do not open the device, use damaged cables, or attempt electrical repairs.",
        ),
        (
            "KB-HW-002",
            "Check an external display connection",
            "An external display is blank or is not detected during ordinary use.",
            (
                "Confirm the display is powered on and its cable is firmly connected.",
                "If available, select the display input normally used for the connected device.",
                "Reconnect the cable once if it is safe to do so.",
            ),
            "Contact support if the display remains blank or the cable or connector appears damaged.",
            "Do not force connectors or change restricted device settings.",
        ),
        (
            "KB-HW-003",
            "Check keyboard and pointing-device connections",
            "A keyboard or mouse has delayed or missing input.",
            (
                "Check that the device is connected using its normal approved connection.",
                "If the device is wireless, check its ordinary power indicator or replaceable battery only as directed by its manufacturer.",
                "Reconnect once and note whether the issue affects one or both input devices.",
            ),
            "Contact support if input remains unreliable or the device shows physical damage.",
            "Do not install unapproved drivers or open the device.",
        ),
        (
            "KB-HW-004",
            "Check headset and camera basics",
            "A work headset or camera is not detected or produces no expected output.",
            (
                "Confirm the device is connected and not physically obstructed.",
                "Check the application's normal audio or camera selection without changing security controls.",
                "Reconnect the device once and note whether another approved application behaves the same way.",
            ),
            "Contact support if the device remains unavailable or if multiple users have the same issue.",
            "Do not record others without authorization or bypass privacy controls.",
        ),
        (
            "KB-HW-005",
            "Check a dock, printer, or external peripheral",
            "A connected dock, printer, or approved peripheral is not detected or produces no output.",
            (
                "Confirm the peripheral is powered and connected using its normal cable or approved connection.",
                "For a printer, check its visible status display and whether paper is available; do not open service panels.",
                "Reconnect once if safe and note any visible status message.",
            ),
            "Contact support if the device remains unavailable, displays a fault, or appears damaged.",
            "Do not open equipment, clear internal jams, or install unapproved software.",
        ),
    ),
    "software": (
        (
            "KB-SW-001",
            "Troubleshoot an application that will not open",
            "An approved work application closes, freezes, or shows a blank view.",
            (
                "Close and reopen the application once using its normal controls.",
                "If appropriate, restart the device at a convenient time and retry.",
                "Note the application name and non-sensitive wording of any error.",
            ),
            "Contact support if the issue continues or prevents an important task.",
            "Do not download replacement software or share confidential files in a support request.",
        ),
        (
            "KB-SW-002",
            "Check a document save or export issue",
            "A document or spreadsheet change does not save or export as expected.",
            (
                "Check for an ordinary save or export confirmation in the application.",
                "If safe, try a new copy in an approved location without including confidential content in the support request.",
                "Record the general action that failed and any non-sensitive error text.",
            ),
            "Contact support if work may be lost or the save/export problem continues.",
            "Avoid repeated actions that could overwrite work; follow the application's approved recovery guidance.",
        ),
        (
            "KB-SW-003",
            "Use approved application updates",
            "An application behaves unexpectedly or may need an update.",
            (
                "Check for update guidance in the organization's approved software source.",
                "Install updates only through the approved method and at a suitable time.",
                "Retry the affected task after the update completes.",
            ),
            "Contact support if no approved update is available or the problem remains.",
            "Do not bypass administrator controls or install software from unknown sources.",
        ),
        (
            "KB-SW-004",
            "Check a work-browser display issue",
            "A work page displays incorrectly or behaves differently in an approved browser.",
            (
                "Reload the page once and check whether other approved pages behave normally.",
                "If permitted, try the same task in another approved browser.",
                "Record the general page behavior without copying confidential page content.",
            ),
            "Contact support if the issue continues across approved browser options.",
            "Do not disable security settings or clear stored data unless approved guidance says to do so.",
        ),
        (
            "KB-SW-005",
            "Check a meeting application's basic settings",
            "A meeting application has a display or audio behavior issue.",
            (
                "Check the application's normal device selection and volume controls.",
                "Leave and rejoin the meeting once if appropriate and permitted.",
                "Note whether the behavior affects one meeting or multiple meetings.",
            ),
            "Contact support if the issue persists or affects a time-sensitive meeting.",
            "Do not record or share meeting content without authorization.",
        ),
    ),
    "network": (
        (
            "KB-NET-001",
            "Check an approved Wi-Fi connection",
            "An approved Wi-Fi connection is unavailable or intermittent.",
            (
                "Check whether the device's normal wireless control is enabled.",
                "Reconnect only to the approved network using the normal connection flow.",
                "Note whether the issue affects one device or multiple people in the area.",
            ),
            "Contact support if the approved network remains unavailable or several users are affected.",
            "Never send passwords or authentication codes in a ticket; do not connect to unknown networks.",
        ),
        (
            "KB-NET-002",
            "Check a wired network connection",
            "A wired network connection is not detected or drops unexpectedly.",
            (
                "Check that the cable is connected at the normal accessible ports.",
                "If safe, reconnect the cable once and check the device's ordinary connection indicator.",
                "Note whether nearby users report the same problem.",
            ),
            "Contact support if the connection remains unavailable or the cable/port appears damaged.",
            "Do not change network configuration or access restricted wiring areas.",
        ),
        (
            "KB-NET-003",
            "Check an approved remote network session",
            "An approved remote connection cannot be established or is interrupted.",
            (
                "Confirm that the device has an ordinary internet connection.",
                "Retry the approved remote connection flow once.",
                "Record the time and non-sensitive error wording if the attempt fails.",
            ),
            "Contact support if the approved connection continues to fail.",
            "Do not bypass remote-access controls or share authentication information.",
        ),
        (
            "KB-NET-004",
            "Check meeting connection quality",
            "A meeting connection is slow or intermittently disrupted.",
            (
                "Check whether other approved work services are also affected.",
                "If appropriate, turn off nonessential video using the meeting application's normal controls.",
                "Note whether the issue affects one participant or multiple participants.",
            ),
            "Contact support if the disruption continues or affects a time-sensitive meeting.",
            "Do not change network security settings or collect other participants' private information.",
        ),
        (
            "KB-NET-005",
            "Report a slow or interrupted work connection",
            "A work network connection or approved service responds slowly or intermittently.",
            (
                "Note the approximate time and the general service affected.",
                "Check whether the issue persists after one normal reconnect.",
                "State whether a workaround is available and how many users appear affected.",
            ),
            "Contact support if work is blocked, several users are affected, or the issue recurs.",
            "Do not include private network addresses, passwords, or confidential service data.",
        ),
    ),
    "access": (
        (
            "KB-ACC-001",
            "Troubleshoot a work-service sign-in loop",
            "A work service repeatedly returns to its sign-in page.",
            (
                "Use the normal organization-provided sign-in entry point.",
                "Close and reopen the service once using the approved browser or application.",
                "Record the non-sensitive message and the general service name.",
            ),
            "Contact support if the loop continues or the service is needed for a time-sensitive task.",
            "Never provide passwords or authentication codes to support or in a ticket; do not bypass sign-in controls.",
        ),
        (
            "KB-ACC-002",
            "Request access through the approved process",
            "A user needs access to an application or work resource.",
            (
                "Identify the resource by its approved, non-confidential name.",
                "Use the organization's approved access-request process, if one is available.",
                "Provide only the business context requested by that process.",
            ),
            "Contact support if the request path is unclear or an existing request needs review.",
            "This article does not grant authorization. Do not ask another person to share their account.",
        ),
        (
            "KB-ACC-003",
            "Handle an expected authentication prompt safely",
            "An expected authentication prompt is not appearing or is delayed.",
            (
                "Check that the normal sign-in flow has reached the expected step.",
                "Retry once using the approved method if the prompt is expected.",
                "Report the general behavior without including any code or approval secret.",
            ),
            "Contact support if the expected prompt remains unavailable or an unexpected prompt appears.",
            "Never approve an unexpected request or disclose authentication codes.",
        ),
        (
            "KB-ACC-004",
            "Respond to an account availability notice",
            "A work account displays an availability, lock, or restriction notice.",
            (
                "Read the notice and follow only its approved self-service guidance, if provided.",
                "Wait before repeated attempts if the notice advises doing so.",
                "Record the general notice wording without including credentials.",
            ),
            "Contact support if approved self-service guidance is unavailable or unsuccessful.",
            "Do not attempt to bypass account protections or use another person's account.",
        ),
        (
            "KB-ACC-005",
            "Check expected access to a shared work resource",
            "An expected shared resource or workspace is not visible or accessible.",
            (
                "Confirm the resource name through an approved source.",
                "Check whether access to the resource is expected for the current task.",
                "Use the approved access-request process if access is needed but not present.",
            ),
            "Contact support if access appears inconsistent with an approved request or the resource is unavailable.",
            "Do not change permissions or attempt to access resources without authorization.",
        ),
    ),
    "other": (
        (
            "KB-OTH-001",
            "Prepare details for an unclear IT issue",
            "The affected IT service or cause of an issue is not yet clear.",
            (
                "Describe what you expected and what happened instead.",
                "Include when the behavior began and whether work is blocked.",
                "Note whether a safe, approved workaround is available.",
            ),
            "Contact support if the issue blocks work, affects multiple people, or remains unclear.",
            "Do not include passwords, authentication codes, private addresses, or confidential content.",
        ),
        (
            "KB-OTH-002",
            "Find the approved employee support path",
            "An employee is unsure where to ask a general IT support question.",
            (
                "Use the employee support entry point provided by the organization.",
                "Choose the closest available IT topic or describe the issue in plain language.",
                "Ask for clarification if the correct queue is not apparent.",
            ),
            "Contact the service desk through an approved channel if the support path cannot be found.",
            "Specific portal locations and team names depend on the organization's configuration.",
        ),
        (
            "KB-OTH-003",
            "Prepare a general IT how-to question",
            "An employee has a non-urgent IT question that does not fit a known issue category.",
            (
                "Describe the task you want to complete and the general tool involved.",
                "Mention what you already tried using approved guidance.",
                "Ask for a safe next step if the guidance is unclear.",
            ),
            "Contact support if the question becomes a work-blocking issue or needs authorized action.",
            "Do not follow unverified instructions that bypass security or access controls.",
        ),
        (
            "KB-OTH-004",
            "Report an unexpected work-tool behavior",
            "A work tool behaves unexpectedly but the symptom does not yet identify a support category.",
            (
                "Describe the visible behavior in ordinary terms.",
                "Include the sequence of normal steps immediately before it occurred.",
                "State whether the behavior is repeatable without sharing confidential content.",
            ),
            "Contact support if the behavior recurs, risks work loss, or affects other users.",
            "Avoid including private employee or company information in screenshots or descriptions.",
        ),
        (
            "KB-OTH-005",
            "Ask for initial support triage",
            "An IT request needs review to determine the appropriate support area.",
            (
                "Summarize the request in one or two sentences.",
                "State the impact, urgency, and any safe workaround that is known.",
                "Leave unknown details marked as unknown rather than guessing.",
            ),
            "Contact support for triage when the category or next step remains uncertain.",
            "This article does not establish priority policy or promise a response time.",
        ),
    ),
}

EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
IPV4_PATTERN = re.compile(
    r"(?<![\d.])(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)"
    r"(?:\.(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)){3}(?![\d.])"
)
PHONE_PATTERN = re.compile(r"(?<!\d)(?:\+?\d[\s().-]*){10,}(?!\d)")
SECRET_ASSIGNMENT_PATTERN = re.compile(
    r"(?i)\b(?:password|passwd|passcode|api[\s_-]?key|secret[\s_-]?token)"
    r"\s*(?:is|=|:)\s*\S+"
)


def build_knowledge_base():
    articles = []
    for category in CATEGORIES:
        for article_id, title, issue_description, steps, contact, warning in ARTICLE_SPECS[category]:
            articles.append(
                {
                    "article_id": article_id,
                    "title": title,
                    "category": category,
                    "issue_description": issue_description,
                    "troubleshooting_steps": list(steps),
                    "contact_support_when": contact,
                    "limitations_or_warnings": warning,
                }
            )
    return {"schema_version": "1.0", "articles": articles}


def scenario_families_by_group():
    families = {}
    for category, specs in SCENARIO_FAMILIES.items():
        for slug, service, article_id, symptoms, p1_eligible in specs:
            group = f"{category.upper()}_{slug.upper()}"
            families[group] = {
                "category": category,
                "slug": slug,
                "service": service,
                "article_id": article_id,
                "symptoms": symptoms,
                "p1_eligible": p1_eligible,
            }
    return families


def priority_for_variant(family, variant_index):
    if variant_index == 0 and family["p1_eligible"]:
        return "P1"
    if variant_index <= 2:
        return "P2"
    if variant_index <= 5:
        return "P3"
    return "P4"


def make_ticket_records(rng):
    records = []
    knowledge_base = build_knowledge_base()
    article_by_id = {article["article_id"]: article for article in knowledge_base["articles"]}
    clarification_count = 0

    for category in CATEGORIES:
        for family_index, (slug, service, article_id, symptoms, p1_eligible) in enumerate(
            SCENARIO_FAMILIES[category]
        ):
            family = {
                "category": category,
                "slug": slug,
                "service": service,
                "article_id": article_id,
                "symptoms": symptoms,
                "p1_eligible": p1_eligible,
            }
            split_group = f"{category.upper()}_{slug.upper()}"

            for variant_index in range(9):
                priority = priority_for_variant(family, variant_index)
                profile_options = PRIORITY_PROFILES[priority]
                if priority == "P2" and slug not in GROUP_SCOPE_FAMILIES:
                    profile_index = 1
                elif priority == "P3" and slug not in GROUP_SCOPE_FAMILIES:
                    profile_index = ((variant_index + family_index) % 2) * 2
                elif priority == "P4" and slug not in GROUP_SCOPE_FAMILIES:
                    profile_index = (variant_index + family_index) % 2
                else:
                    profile_index = (variant_index + family_index) % len(profile_options)
                profile = profile_options[profile_index]
                employee_reply = profile["employee_replies"][
                    (variant_index + family_index) % len(profile["employee_replies"])
                ]
                symptom = symptoms[variant_index % len(symptoms)]
                style_index = (variant_index // len(symptoms) + family_index) % len(
                    DESCRIPTION_TEMPLATES
                )
                description = DESCRIPTION_TEMPLATES[style_index].format(
                    service=service,
                    symptom=symptom,
                )
                conversation = [
                    {
                        "speaker": "assistant",
                        "text": CATEGORY_QUESTIONS[category].format(service=service),
                    },
                    {
                        "speaker": "employee",
                        "text": (
                            "{reply} The issue is with {service}."
                            if variant_index % 2 == 0
                            else "For {service}: {reply}"
                        ).format(reply=employee_reply, service=service),
                    },
                    {
                        "speaker": "assistant",
                        "text": ACKNOWLEDGEMENTS[
                            (variant_index + family_index) % len(ACKNOWLEDGEMENTS)
                        ].format(service=service),
                    },
                ]
                article = article_by_id[article_id]
                article_step = article["troubleshooting_steps"][0]
                response_templates = (
                    "Thanks for explaining that {service} {symptom}. {title} ({article_id}) suggests: {step} If it continues, an agent can review.",
                    "For {service}, a safe first check from {article_id} is: {step} An agent can review if the issue persists.",
                    "The report says {service} {symptom}. A possible first check in {title} is: {step} Please stop if the step is unsafe or unavailable.",
                )
                response = response_templates[style_index].format(
                    service=service,
                    symptom=symptom,
                    title=article["title"],
                    article_id=article_id,
                    step=article_step,
                )
                summary_templates = (
                    "{service_cap} {symptom}; reported impact: {impact}. Urgency: {urgency}.",
                    "Reported: {service} {symptom}. Scope: {impact}. {urgency}.",
                    "{service_cap} issue ({symptom}); {impact}; {urgency}.",
                )
                summary = summary_templates[style_index].format(
                    service=service,
                    service_cap=service[0].upper() + service[1:],
                    symptom=symptom,
                    impact=profile["impact"],
                    urgency=profile["urgency"],
                )
                records.append(
                    {
                        "ticket_id": "",
                        "description": description,
                        "conversation": json.dumps(
                            conversation, ensure_ascii=False, separators=(",", ":")
                        ),
                        "issue_category": category,
                        "impact": profile["impact"],
                        "urgency": profile["urgency"],
                        "priority": priority,
                        "assigned_team": TEAM_BY_CATEGORY[category],
                        "summary_reference": summary,
                        "knowledge_article_ids": json.dumps(
                            [article_id], ensure_ascii=False, separators=(",", ":")
                        ),
                        "response_reference": response,
                        "split_group": split_group,
                        "sensitive_content_flag": "false",
                        "scenario_symptom": symptom,
                        "scenario_variant": str(variant_index),
                        "clarification_required": "false",
                        "missing_information": "[]",
                        "priority_evidence": profile["evidence"],
                    }
                )

            clarification_count += 1
            missing_information = (
                [
                    "affected work tool or service",
                    "what was expected versus observed",
                    "number of affected users",
                    "whether work is blocked or a workaround exists",
                ]
                if category == "other"
                else [
                    "observable symptom",
                    "number of affected users",
                    "work impact and available workaround",
                ]
            )
            clarification_articles = (
                [article_id]
                if category == "other" and article_id in ("KB-OTH-004", "KB-OTH-005")
                else []
            )
            clarification_description = (
                f"I'm having an issue with {service}, but I have not described the behavior or impact yet."
            )
            records.append(
                {
                    "ticket_id": "",
                    "description": clarification_description,
                    "conversation": json.dumps(
                        [{"speaker": "assistant", "text": CLARIFICATION_MESSAGES[category]}],
                        ensure_ascii=False,
                        separators=(",", ":"),
                    ),
                    "issue_category": category,
                    "impact": "Not stated",
                    "urgency": "Not stated",
                    "priority": "",
                    "assigned_team": TEAM_BY_CATEGORY[category],
                    "summary_reference": (
                        f"Clarification required for {service}; symptom, impact, and priority are not inferred."
                    ),
                    "knowledge_article_ids": json.dumps(
                        clarification_articles, ensure_ascii=False, separators=(",", ":")
                    ),
                    "response_reference": CLARIFICATION_MESSAGES[category],
                    "split_group": split_group,
                    "sensitive_content_flag": "false",
                    "scenario_symptom": "unspecified",
                    "scenario_variant": "clarification",
                    "clarification_required": "true",
                    "missing_information": json.dumps(
                        missing_information, ensure_ascii=False, separators=(",", ":")
                    ),
                    "priority_evidence": (
                        "Not assigned: impact and urgency are not stated; ask clarifying questions."
                    ),
                }
            )

    if clarification_count != 50:
        raise ValueError(f"Expected 50 clarification cases; generated {clarification_count}.")
    rng.shuffle(records)
    for number, record in enumerate(records, start=1):
        record["ticket_id"] = f"SYN-{number:04d}"
    return records


def render_csv(records):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(
        stream,
        fieldnames=FIELDNAMES,
        extrasaction="raise",
        lineterminator="\n",
    )
    writer.writeheader()
    writer.writerows(records)
    return stream.getvalue()


def render_knowledge_base(knowledge_base):
    return json.dumps(knowledge_base, ensure_ascii=False, indent=2) + "\n"


def check_content_safety(csv_text, knowledge_text):
    combined = csv_text + "\n" + knowledge_text
    checks = (
        ("email-like value", EMAIL_PATTERN),
        ("IPv4-like value", IPV4_PATTERN),
        ("phone-like value", PHONE_PATTERN),
        ("credential assignment", SECRET_ASSIGNMENT_PATTERN),
    )
    return [label for label, pattern in checks if pattern.search(combined)]


def validate_files(csv_path=CSV_PATH, kb_path=KB_PATH):
    errors = []
    with csv_path.open("r", encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source)
        header = reader.fieldnames or []
        rows = list(reader)
    knowledge_text = kb_path.read_text(encoding="utf-8")
    knowledge_base = json.loads(knowledge_text)
    csv_text = csv_path.read_text(encoding="utf-8")

    if tuple(header) != FIELDNAMES:
        errors.append("CSV header does not exactly match the required field order.")
    if len(rows) != 500:
        errors.append(f"Expected 500 ticket records; found {len(rows)}.")

    missing_value_count = sum(
        1
        for row in rows
        for field in FIELDNAMES
        if field != "priority" and not (row.get(field) or "").strip()
    )
    if missing_value_count:
        errors.append(f"Found {missing_value_count} missing/blank field values.")

    clarification_rows = [
        row for row in rows if row.get("clarification_required", "") == "true"
    ]
    invalid_clarification_flag_count = sum(
        1 for row in rows if row.get("clarification_required", "") not in ("true", "false")
    )
    if invalid_clarification_flag_count:
        errors.append(
            f"Found {invalid_clarification_flag_count} invalid clarification_required values."
        )
    invalid_blank_priority_count = sum(
        1
        for row in rows
        if (not row.get("priority", "").strip())
        != (row.get("clarification_required", "") == "true")
    )
    if invalid_blank_priority_count:
        errors.append(
            f"Found {invalid_blank_priority_count} records with priority/clarification state mismatch."
        )

    ids = [row.get("ticket_id", "") for row in rows]
    descriptions = [(row.get("description", "").strip().casefold()) for row in rows]
    duplicate_id_count = len(ids) - len(set(ids))
    duplicate_description_count = len(descriptions) - len(set(descriptions))
    duplicate_row_count = len(rows) - len(
        {tuple(row.get(field, "") for field in FIELDNAMES) for row in rows}
    )
    if duplicate_id_count or duplicate_description_count or duplicate_row_count:
        errors.append(
            "Duplicate ticket identifiers, descriptions, or complete records were found."
        )

    category_counts = Counter(row.get("issue_category", "") for row in rows)
    invalid_category_count = sum(
        1 for row in rows if row.get("issue_category", "") not in CATEGORIES
    )
    if invalid_category_count:
        errors.append(f"Found {invalid_category_count} invalid category labels.")
    if category_counts != Counter({category: 100 for category in CATEGORIES}):
        errors.append("Category distribution does not contain exactly 100 records per category.")

    priority_counts = Counter(row.get("priority", "") for row in rows)
    invalid_priority_count = sum(
        1
        for row in rows
        if row.get("priority", "") and row.get("priority", "") not in PRIORITIES
    )
    if invalid_priority_count:
        errors.append(f"Found {invalid_priority_count} invalid priority labels.")
    if priority_counts != Counter(EXPECTED_PRIORITY_COUNTS):
        errors.append("Priority distribution differs from the documented synthetic design.")

    invalid_team_count = sum(
        1
        for row in rows
        if row.get("assigned_team") != TEAM_BY_CATEGORY.get(row.get("issue_category", ""))
    )
    if invalid_team_count:
        errors.append(f"Found {invalid_team_count} category/team mismatches.")

    valid_priority_pairs = {
        priority: {
            (profile["impact"], profile["urgency"])
            for profile in profiles
        }
        for priority, profiles in PRIORITY_PROFILES.items()
    }
    invalid_priority_pair_count = sum(
        1
        for row in rows
        if row.get("clarification_required") != "true"
        if (row.get("impact", ""), row.get("urgency", ""))
        not in valid_priority_pairs.get(row.get("priority", ""), set())
    )
    invalid_priority_pair_count += sum(
        1
        for row in clarification_rows
        if row.get("impact") != "Not stated" or row.get("urgency") != "Not stated"
    )
    if invalid_priority_pair_count:
        errors.append(f"Found {invalid_priority_pair_count} inconsistent impact/urgency/priority labels.")

    if not isinstance(knowledge_base, dict) or not isinstance(
        knowledge_base.get("articles"), list
    ):
        errors.append("Knowledge base JSON must contain an articles array.")
        articles = []
    else:
        articles = knowledge_base["articles"]
    article_ids = [article.get("article_id", "") for article in articles]
    duplicate_article_count = len(article_ids) - len(set(article_ids))
    if len(articles) != 25:
        errors.append(f"Expected 25 knowledge articles; found {len(articles)}.")
    if duplicate_article_count:
        errors.append(f"Found {duplicate_article_count} duplicate knowledge article IDs.")
    article_by_id = {article.get("article_id", ""): article for article in articles}
    kb_required_fields = (
        "article_id",
        "title",
        "category",
        "issue_description",
        "troubleshooting_steps",
        "contact_support_when",
        "limitations_or_warnings",
    )
    invalid_article_count = sum(
        1
        for article in articles
        if any(not article.get(field) for field in kb_required_fields)
        or article.get("category") not in CATEGORIES
        or not isinstance(article.get("troubleshooting_steps"), list)
    )
    if invalid_article_count:
        errors.append(f"Found {invalid_article_count} invalid knowledge articles.")

    invalid_reference_count = 0
    invalid_reference_category_count = 0
    for row in rows:
        try:
            references = json.loads(row.get("knowledge_article_ids", ""))
        except json.JSONDecodeError:
            invalid_reference_count += 1
            continue
        if not isinstance(references, list):
            invalid_reference_count += 1
            continue
        for reference in references:
            article = article_by_id.get(reference)
            if article is None:
                invalid_reference_count += 1
            elif article.get("category") != row.get("issue_category"):
                invalid_reference_category_count += 1
    if invalid_reference_count:
        errors.append(f"Found {invalid_reference_count} invalid knowledge article references.")
    if invalid_reference_category_count:
        errors.append(
            f"Found {invalid_reference_category_count} references to an article in another category."
        )

    families_by_group = scenario_families_by_group()
    invalid_scenario_count = 0
    invalid_article_relevance_count = 0
    invalid_clarification_count = 0
    invalid_priority_evidence_count = 0
    for row in rows:
        family = families_by_group.get(row.get("split_group", ""))
        if family is None:
            invalid_scenario_count += 1
            continue
        category = row.get("issue_category", "")
        clarification = row.get("clarification_required") == "true"
        try:
            references = json.loads(row.get("knowledge_article_ids", ""))
            missing_info = json.loads(row.get("missing_information", ""))
            conversation = json.loads(row.get("conversation", ""))
        except json.JSONDecodeError:
            invalid_scenario_count += 1
            continue
        if not isinstance(missing_info, list) or not isinstance(conversation, list):
            invalid_scenario_count += 1
            continue
        if category != family["category"]:
            invalid_scenario_count += 1
        if clarification:
            valid_clarification_references = (
                [family["article_id"]]
                if category == "other" and family["article_id"] in ("KB-OTH-004", "KB-OTH-005")
                else []
            )
            if (
                row.get("scenario_symptom") != "unspecified"
                or row.get("scenario_variant") != "clarification"
                or not missing_info
                or row.get("priority")
                or references != valid_clarification_references
                or not row.get("response_reference", "").strip()
            ):
                invalid_clarification_count += 1
        else:
            symptom = row.get("scenario_symptom", "")
            employee_turns = [
                turn.get("text", "")
                for turn in conversation
                if isinstance(turn, dict) and turn.get("speaker") == "employee"
            ]
            expected_replies = {
                reply
                for profile in PRIORITY_PROFILES.get(row.get("priority", ""), ())
                for reply in profile["employee_replies"]
            }
            if (
                symptom not in family["symptoms"]
                or symptom not in row.get("description", "")
                or row.get("scenario_variant") not in {str(index) for index in range(9)}
                or missing_info
                or references != [family["article_id"]]
                or (
                    not row.get("impact", "").startswith("One user")
                    and family["slug"] not in GROUP_SCOPE_FAMILIES
                )
                or not any(
                    reply in employee_turn
                    for reply in expected_replies
                    for employee_turn in employee_turns
                )
            ):
                invalid_scenario_count += 1
            if row.get("priority_evidence") not in {
                profile["evidence"]
                for profile in PRIORITY_PROFILES.get(row.get("priority", ""), ())
            }:
                invalid_priority_evidence_count += 1
        if any(
            article_by_id.get(reference, {}).get("category") != category
            for reference in references
        ):
            invalid_article_relevance_count += 1
    if len(clarification_rows) != 50:
        errors.append(f"Expected 50 clarification-required records; found {len(clarification_rows)}.")
    if invalid_scenario_count:
        errors.append(f"Found {invalid_scenario_count} scenario-family/symptom mismatches.")
    if invalid_clarification_count:
        errors.append(f"Found {invalid_clarification_count} invalid clarification records.")
    if invalid_article_relevance_count:
        errors.append(f"Found {invalid_article_relevance_count} semantically mismatched article links.")
    if invalid_priority_evidence_count:
        errors.append(f"Found {invalid_priority_evidence_count} unsupported priority evidence values.")

    missing_split_count = sum(1 for row in rows if not row.get("split_group", "").strip())
    split_group_counts = Counter(row.get("split_group", "") for row in rows)
    if missing_split_count:
        errors.append(f"Found {missing_split_count} records without a split_group.")
    if (
        set(split_group_counts) != set(families_by_group)
        or len(split_group_counts) != 50
        or any(count != 10 for count in split_group_counts.values())
    ):
        errors.append("Expected 50 scenario-family split groups with 10 records per group.")

    sensitive_counts = Counter(row.get("sensitive_content_flag", "") for row in rows)
    invalid_sensitive_flag_count = sum(
        1 for row in rows if row.get("sensitive_content_flag", "") not in ("true", "false")
    )
    if invalid_sensitive_flag_count:
        errors.append(f"Found {invalid_sensitive_flag_count} invalid sensitive-content flags.")
    if sensitive_counts != Counter({"false": 500}):
        errors.append("Expected all synthetic records to have sensitive_content_flag=false.")

    safety_hits = check_content_safety(csv_text, knowledge_text)
    if safety_hits:
        errors.append("Sensitive-pattern scan flagged: " + ", ".join(safety_hits) + ".")

    summary = {
        "ticket_count": len(rows),
        "category_distribution": {category: category_counts.get(category, 0) for category in CATEGORIES},
        "priority_distribution": {priority: priority_counts.get(priority, 0) for priority in PRIORITIES},
        "unassigned_priority_count": priority_counts.get("", 0),
        "missing_value_count": missing_value_count,
        "clarification_required_count": len(clarification_rows),
        "invalid_clarification_flag_count": invalid_clarification_flag_count,
        "priority_clarification_state_mismatch_count": invalid_blank_priority_count,
        "duplicate_ticket_id_count": duplicate_id_count,
        "duplicate_description_count": duplicate_description_count,
        "duplicate_complete_record_count": duplicate_row_count,
        "invalid_category_count": invalid_category_count,
        "invalid_priority_count": invalid_priority_count,
        "category_team_mismatch_count": invalid_team_count,
        "impact_urgency_priority_mismatch_count": invalid_priority_pair_count,
        "scenario_family_symptom_mismatch_count": invalid_scenario_count,
        "invalid_clarification_record_count": invalid_clarification_count,
        "semantically_mismatched_article_link_count": invalid_article_relevance_count,
        "unsupported_priority_evidence_count": invalid_priority_evidence_count,
        "knowledge_article_count": len(articles),
        "duplicate_article_id_count": duplicate_article_count,
        "invalid_knowledge_article_count": invalid_article_count,
        "invalid_knowledge_reference_count": invalid_reference_count,
        "cross_category_knowledge_reference_count": invalid_reference_category_count,
        "missing_split_group_count": missing_split_count,
        "split_group_count": len(split_group_counts),
        "sensitive_content_flag_distribution": {
            flag: sensitive_counts.get(flag, 0) for flag in ("false", "true")
        },
        "invalid_sensitive_content_flag_count": invalid_sensitive_flag_count,
        "sensitive_pattern_hits": safety_hits,
        "errors": errors,
    }
    if errors:
        raise ValueError("Dataset validation failed:\n- " + "\n- ".join(errors))
    return summary


def print_summary(summary, reproducibility=None):
    print("Synthetic dataset validation: PASS")
    print(f"Ticket records: {summary['ticket_count']}")
    print("Category distribution:")
    for category, count in summary["category_distribution"].items():
        print(f"  {category}: {count}")
    print("Priority distribution:")
    for priority, count in summary["priority_distribution"].items():
        print(f"  {priority}: {count}")
    print(f"  unassigned for clarification: {summary['unassigned_priority_count']}")
    print(f"Clarification-required records: {summary['clarification_required_count']}")
    print(f"Knowledge articles: {summary['knowledge_article_count']}")
    print(
        "Knowledge references: "
        f"{summary['invalid_knowledge_reference_count']} invalid, "
        f"{summary['cross_category_knowledge_reference_count']} cross-category"
    )
    print(
        "Missing values / duplicate descriptions / invalid labels: "
        f"{summary['missing_value_count']} / "
        f"{summary['duplicate_description_count']} / "
        f"{summary['invalid_category_count'] + summary['invalid_priority_count']}"
    )
    print(
        "Scenario/article/priority consistency: "
        f"{summary['scenario_family_symptom_mismatch_count']} scenario mismatches, "
        f"{summary['semantically_mismatched_article_link_count']} article mismatches, "
        f"{summary['impact_urgency_priority_mismatch_count']} priority mismatches"
    )
    print(
        f"Split groups: {summary['split_group_count']} "
        f"({summary['missing_split_group_count']} records missing a group)"
    )
    print(f"Sensitive-content flags: {summary['sensitive_content_flag_distribution']}")
    print(f"Sensitive-pattern scan: {summary['sensitive_pattern_hits'] or 'PASS'}")
    if reproducibility is not None:
        print(f"Fixed-seed byte-for-byte regeneration: {'PASS' if reproducibility else 'FAIL'}")


def preflight_targets():
    conflicts = []
    own_script = SCRIPT_PATH.resolve()
    for target in TARGET_PATHS:
        if target.resolve() == own_script:
            if not target.is_file():
                conflicts.append(target)
            continue
        if target.exists():
            conflicts.append(target)
    if conflicts:
        print("ERROR: Target path conflict(s); no output files were written:", file=sys.stderr)
        for path in conflicts:
            print(f"  {path}", file=sys.stderr)
        return False
    return True


def write_new_outputs(csv_text, knowledge_text):
    outputs = ((CSV_PATH, csv_text), (KB_PATH, knowledge_text))
    created_paths = []
    try:
        for path, content in outputs:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("x", encoding="utf-8", newline="") as target:
                created_paths.append(path)
                target.write(content)
    except OSError:
        for path in created_paths:
            if path.exists():
                path.unlink()
        raise


def regenerate_outputs(csv_text, knowledge_text):
    if not CSV_PATH.is_file() or not KB_PATH.is_file():
        raise FileNotFoundError(
            "--regenerate requires the existing CSV and knowledge-base JSON files."
        )

    temporary_paths = []
    try:
        for destination, content in ((CSV_PATH, csv_text), (KB_PATH, knowledge_text)):
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                newline="",
                dir=str(destination.parent),
                delete=False,
            ) as temporary:
                temporary.write(content)
                temporary_paths.append(Path(temporary.name))

        validate_files(temporary_paths[0], temporary_paths[1])
        os.replace(str(temporary_paths[0]), str(CSV_PATH))
        temporary_paths.pop(0)
        os.replace(str(temporary_paths[0]), str(KB_PATH))
        temporary_paths.pop(0)
    finally:
        for path in temporary_paths:
            if path.exists():
                path.unlink()


def verify_existing_outputs():
    if not CSV_PATH.is_file() or not KB_PATH.is_file():
        print(
            "ERROR: Verification requires both generated CSV and knowledge-base JSON files.",
            file=sys.stderr,
        )
        return 2
    rng = random.Random(SEED)
    expected_records = make_ticket_records(rng)
    expected_knowledge_base = build_knowledge_base()
    expected_csv = render_csv(expected_records).encode("utf-8")
    expected_kb = render_knowledge_base(expected_knowledge_base).encode("utf-8")
    actual_csv = CSV_PATH.read_bytes()
    actual_kb = KB_PATH.read_bytes()
    summary = validate_files()
    reproducible = actual_csv == expected_csv and actual_kb == expected_kb
    print_summary(summary, reproducibility=reproducible)
    if not reproducible:
        print("ERROR: Existing files differ from fixed-seed generator output.", file=sys.stderr)
        return 1
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--verify-only",
        action="store_true",
        help="validate existing CSV/JSON and compare them with fixed-seed output without writing",
    )
    modes.add_argument(
        "--regenerate",
        action="store_true",
        help="replace only the existing generated CSV and knowledge-base JSON after validating staged output",
    )
    arguments = parser.parse_args()
    if arguments.verify_only:
        return verify_existing_outputs()

    if arguments.regenerate:
        rng = random.Random(SEED)
        records = make_ticket_records(rng)
        knowledge_base = build_knowledge_base()
        csv_text = render_csv(records)
        knowledge_text = render_knowledge_base(knowledge_base)
        regenerate_outputs(csv_text, knowledge_text)
        summary = validate_files()
        reproducible = (
            CSV_PATH.read_bytes() == csv_text.encode("utf-8")
            and KB_PATH.read_bytes() == knowledge_text.encode("utf-8")
        )
        print_summary(summary, reproducibility=reproducible)
        print(f"CSV: {CSV_PATH.relative_to(ROOT)}")
        print(f"Knowledge base: {KB_PATH.relative_to(ROOT)}")
        return 0

    if not preflight_targets():
        return 2

    rng = random.Random(SEED)
    records = make_ticket_records(rng)
    knowledge_base = build_knowledge_base()
    csv_text = render_csv(records)
    knowledge_text = render_knowledge_base(knowledge_base)
    write_new_outputs(csv_text, knowledge_text)

    summary = validate_files()
    reproducible = (
        CSV_PATH.read_bytes() == csv_text.encode("utf-8")
        and KB_PATH.read_bytes() == knowledge_text.encode("utf-8")
    )
    if not reproducible:
        raise ValueError("Written dataset does not match the fixed-seed generated content.")
    print_summary(summary, reproducibility=reproducible)
    print(f"CSV: {CSV_PATH.relative_to(ROOT)}")
    print(f"Knowledge base: {KB_PATH.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
