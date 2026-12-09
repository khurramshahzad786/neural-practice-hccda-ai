"""Quick Revision: the whole HCCDA-AI exam on one page (based on the revision guide shared by Corvit)."""

from __future__ import annotations

import streamlit as st

import logic as L
import ui
from views.progress import OUTLINE

# (topic, module weight %, must-know)
CHEAT_SHEET = [
    ("AI history", 24, "1950 Turing test · 1956 Dartmouth workshop (the term \"AI\") · 1997 Deep Blue · "
                       "2012 AlexNet · 2016 AlphaGo · 2017 Transformer"),
    ("AI, ML and DL", 24, "Deep learning ⊂ machine learning ⊂ AI. Three schools: symbolism, connectionism, "
                          "behaviourism"),
    ("Huawei AI stack", 24, "Ascend chips → CANN → MindSpore → ModelArts, plus Pangu models and EI APIs. "
                            "Full-stack, all-scenario"),
    ("Requirement analysis", 10, "Goal → input/output → task type → feasibility → choose API / ExeML / custom "
                                 "model / foundation model → acceptance criteria"),
    ("OCR API call", 8, "Subscribe in the same region → AK/SK + project ID, or an IAM token (X-Subject-Token) → "
                        "call with X-Auth-Token → post-process → clean up. AP-Singapore = ap-southeast-3"),
    ("ModelArts", 13, "ExeML (zero-code), Notebook, Training, Model management, real-time / batch / edge "
                      "services, AI Gallery. MoXing copy_parallel moves files to and from OBS"),
    ("Large models", 10, "Pre-train → adapt (prompting, RAG, fine-tuning / LoRA, RLHF). Transformer architecture. "
                         "Pangu L0 foundation · L1 industry · L2 scenario"),
    ("Diffusion", 25, "Forward process adds noise; the model learns the reverse denoising. Stable Diffusion = "
                      "VAE + U-Net + CLIP text encoder, working in latent space"),
    ("SD parameters", 25, "Prompt, negative prompt, sampling steps, CFG scale, seed, resolution, denoising "
                          "strength (img2img), LoRA"),
    ("ControlNet vs IP-Adapter", 25, "ControlNet controls structure (Canny edges, OpenPose, depth, segmentation). "
                                     "IP-Adapter is an image prompt: it takes style or subject from a reference "
                                     "image (decoupled cross-attention)"),
    ("Logo poster flow", 25, "Prepare the logo / control image → prompt → ControlNet (+ IP-Adapter) → generate → "
                             "refine → post-process → publish"),
    ("Testing", 10, "Test-oracle problem. Precision = TP / (TP + FP), recall = TP / (TP + FN), F1. Robustness, "
                    "fairness, performance. Results drive the next iteration"),
]

LAB_DRILL = [
    ("api", "API task", ["Enable the OCR API in AP-Singapore", "Get AK/SK and the project ID",
                         "Call it with the SDK or Online Debugging", "Save and parse the output",
                         "Delete keys and resources as instructed"]),
    ("model_training", "ModelArts task", ["Open a notebook", "Copy code and model to OBS with MoXing",
                                          "Create the model", "Deploy a real-time service", "Predict",
                                          "Stop and delete the service"]),
    ("auto_awesome", "ExeML task", ["Download the dataset and upload it to OBS",
                                    "Create an ExeML project of the right type", "Label the data", "Train",
                                    "Check the evaluation", "Deploy and test", "Stop and delete"]),
]

TRAPS = [
    "Subscribing to a service in one region and calling it in another.",
    "A model path that does not end at the model/ folder.",
    "Forgetting to clean up resources: cleanup is marked in the lab exam.",
    "Mixing up ControlNet (structure) and IP-Adapter (style or subject).",
    "Judging a model by accuracy on imbalanced data: use precision, recall and F1.",
]

WEEK = [
    ("D-7", "AI Painting (25%): Stable Diffusion, ControlNet, IP-Adapter. Practise the Course Material set."),
    ("D-6", "Intro to AI (24%) and Large Models (10%), then their questions in the Question Bank."),
    ("D-5", "Lab practice on KooLabs: the OCR API and a ModelArts image task, end to end."),
    ("D-4", "ModelArts (13%) and one ExeML practice project."),
    ("D-3", "Requirement Analysis, OCR and Testing (28% together), then their questions."),
    ("D-2", "A full Mock Exam, then review every wrong answer in the Mistake Notebook."),
    ("D-1", "This page and your weak topics only. Rest."),
]


def go(page: str) -> None:
    L.ss().goto = page


def _cards() -> str:
    return "".join(
        f'<div class="np-rev-card"><div class="hd"><b>{ui.esc(topic)}</b><span class="w">{weight}%</span></div>'
        f'<p>{ui.esc(text)}</p></div>' for topic, weight, text in CHEAT_SHEET)


def _drill() -> str:
    return "".join(
        f'<div class="np-rev-card"><div class="hd"><b>{ui.icon(ic)} {ui.esc(title)}</b></div>'
        f'<ol>{"".join(f"<li>{ui.esc(step)}</li>" for step in steps)}</ol></div>' for ic, title, steps in LAB_DRILL)


def render() -> None:
    ui.page_header("Quick Revision", "The whole HCCDA-AI exam on one page: key facts, the lab drill and common "
                   "traps.", crumb="Quick Revision", art="bolt")
    with st.container(key="rev_stats"):
        ui.stat_row([
            ui.stat_card("assignment", "2 parts", "Theory questions + a 2-hour lab", "blue"),
            ui.stat_card("timer", "180 min", "Total exam time", "violet"),
            ui.stat_card("verified", "60/100", "Pass mark", "green"),
            ui.stat_card("workspace_premium", "3 years", "Certificate valid", "amber"),
        ])

    st.markdown("##### Cheat sheet · the must-know facts")
    ui.html_block(f'<div class="np-rev-grid">{_cards()}</div>')

    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("##### Exam weighting")
        ui.html_block("".join(
            f'<div class="np-bar"><div class="lbl"><span>{ui.esc(name)}</span><b>{w}%</b></div>'
            f'<div class="trk"><div class="fill brand" style="width:{w * 4}%"></div></div></div>'
            for name, w, _ in OUTLINE))
    with right:
        st.markdown("##### Common traps")
        ui.html_block('<div class="np-rev-traps">' + "".join(
            f'<div>{ui.icon("warning")}<span>{ui.esc(t)}</span></div>' for t in TRAPS) + "</div>")

    st.markdown("##### Lab exam drill · practise each until it takes under 35 minutes")
    ui.html_block(f'<div class="np-rev-grid three">{_drill()}</div>')

    st.markdown("##### Final week")
    ui.html_block('<div class="np-rev-week">' + "".join(
        f'<div><b>{d}</b><span>{ui.esc(text)}</span></div>' for d, text in WEEK) + "</div>")

    with st.container(key="row_rev_actions"):
        a, b, c = st.columns(3)
        a.button("Practice", key="rev_practice", width="stretch", icon=":material/quiz:", on_click=go,
                 args=("practice",))
        b.button("Mock", key="rev_mock", width="stretch", icon=":material/timer:", on_click=go,
                 args=("mock",))
        c.button("Mistakes", key="rev_mistakes", type="primary", width="stretch",
                 icon=":material/edit_note:", on_click=go, args=("mistakes",))
    st.caption("Based on the HCCDA-AI revision guide shared by Corvit for exam preparation.")
    ui.footer()
