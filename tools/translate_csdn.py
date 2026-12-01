"""English translations (by Neural ThinkPad) of two public Chinese HCCDA-AI question banks on CSDN.

Originals (verbatim Chinese transcriptions) are kept in tools/web_sources/.
Only questions whose answer is given on the page are included (9 unanswered multi-answer
questions from the 2023 post are left out). Corrections are flagged "disputed" and explained.

Usage: python tools/translate_csdn.py   -> writes tools/transcriptions/csdn/csdn_en.json
"""

from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).resolve().parent / "transcriptions" / "csdn" / "csdn_en.json"
URL = {"2023": "https://damodev.csdn.net/6a437081662f9a54cb86a544.html",
       "2026": "https://damodev.csdn.net/6a43687710ee7a33f284ae3c.html"}
TF = ["True", "False"]
STAGES = ["Computational intelligence", "Perceptual intelligence", "Cognitive intelligence"]

# (post, qnum, type, stem, options, answer, explanation, flags)
QUESTIONS = [
    ("2023", 1, "tf", "Visual tracking is a mid-level computer vision task.", TF, "False", "", []),
    ("2023", 2, "tf", "Medical insurance claim processing can be simplified by using the Huawei Cloud EI text "
     "recognition (OCR) API.", TF, "True", "", []),
    ("2023", 3, "tf", "ModelArts resource scheduling can be divided into two modes: Turbo and Economic.", TF, "True",
     "Note: the other CSDN post lists three ModelArts training modes (Turbo, Regular and Economic).", []),
    ("2023", 4, "tf", "A lack of computing power is a current challenge facing computer vision technology.", TF,
     "False", "", []),
    ("2023", 5, "tf", "The BLEU metric is commonly used in the field of machine translation.", TF, "True", "", []),
    ("2023", 6, "tf", "ModelArts ExeML (automatic learning) is intended for algorithm engineers doing engineering "
     "project development.", TF, "False", "", []),
    ("2023", 7, "tf", "Huawei's self-developed Ascend chips are designed specifically for AI computing.", TF, "True",
     "", []),
    ("2023", 8, "tf", "The ModelArts intelligent labeling feature labels samples automatically based on "
     "reinforcement learning.", TF, "False", "", []),
    ("2023", 9, "tf", "Challenges facing speech interaction include non-uniform input, background noise and poor "
     "model effectiveness.", TF, "True", "", []),
    ("2023", 10, "single", "When a machine can understand and think, and make decisions like a human, which stage "
     "has AI entered?", STAGES + ["Autonomous intelligence"], "C", "", []),
    ("2023", 11, "single", "Which AI technology is used in medical image analysis?",
     ["Computer vision", "Natural language processing", "Speech recognition", "Recommendation system"], "A", "", []),
    ("2023", 12, "single", "Which Huawei Cloud EI API provides an object detection service?",
     ["Image Recognition", "Image Search", "Content Moderation", "Speech Interaction"], "A", "", []),
    ("2023", 13, "single", "Entity-level sentiment analysis belongs to which subtask category of natural language "
     "processing services?", ["Language understanding", "Language generation", "Machine translation", "Image search"],
     "A", "", []),
    ("2023", 14, "single", "In a customer-service quality inspection scenario, which capability of the Speech "
     "Interaction Service is used?", ["Real-time speech transcription", "Recorded audio file recognition",
                                       "Speech synthesis", "Short sentence recognition"], "B", "", []),
    ("2023", 15, "single", "Which of the following is NOT a function of the ModelArts model repository?",
     ["Importing trained models", "Importing custom images", "Importing customized templates",
      "Importing model templates"], "C", "", []),
    ("2023", 16, "single", "Which of the following is NOT a ModelArts AI model compression technique?",
     ["Model pruning", "Model quantization", "Model optimization", "Network distillation"], "C", "", []),
    ("2023", 17, "single", "Which of the following is NOT a challenge facing speech interaction?",
     ["Lighting changes", "Non-uniform input", "Noise", "Model effectiveness"], "A", "", []),
    ("2023", 18, "single", "Image analysis belongs to mid-level computer vision. Which of the following elements does "
     "NOT belong to image analysis?", ["Edge", "Scene", "Orientation", "Texture"], "B", "", []),
    ("2023", 19, "single", "Smart speakers belong to which stage of AI technology?",
     STAGES + ["Arithmetic intelligence"], "B", "", []),
    ("2023", 20, "single", "Search-by-image mainly uses which AI technology?",
     ["Computer vision", "Natural language processing", "Speech processing", "Recommendation system"], "A", "", []),
    ("2023", 21, "single", "Different data sources can cooperate to train a model while keeping data private and "
     "secure, further breaking through the data bottleneck. What is this learning method called?",
     ["Private learning", "Federated learning", "Reinforcement learning", "Active learning"], "B", "", []),
    ("2026", 1, "single", "Which of the following is NOT a computer vision task?",
     ["Semantic understanding", "Visual tracking", "Action recognition", "Image retrieval"], "A",
     "Semantic understanding usually belongs to natural language processing and deals with the meaning of text, not "
     "visual information. Visual tracking, action recognition and image retrieval are typical computer vision tasks.",
     []),
    ("2026", 2, "single", "Which of the following modes is NOT supported by the ModelArts training platform?",
     ["Quick mode", "Turbo mode", "Economic mode", "Regular mode"], "A",
     "According to the ModelArts documentation, training jobs support Turbo (high performance), Regular (general) "
     "and Economic modes. There is no 'Quick' mode.", []),
    ("2026", 3, "single", "Recognizing logistics electronic waybills belongs to which application scenario of the "
     "Huawei Cloud text recognition (OCR) service?", ["General OCR", "Receipt OCR", "ID document OCR", "Industry OCR"],
     "D", "Logistics waybills have a fixed, industry-specific layout, so Huawei Cloud OCR classifies this kind of "
     "document recognition as industry OCR.", []),
    ("2026", 4, "single", "With AI, a camera can perform face recognition. Which stage of AI does this belong to?",
     ["Computational intelligence", "Arithmetic intelligence", "Perceptual intelligence", "Cognitive intelligence"],
     "C", "Face recognition is perceptual intelligence: machines use sensors such as cameras and microphones to obtain "
     "and recognize information from the outside world. Computational intelligence focuses on fast computing and "
     "storage; cognitive intelligence involves deeper understanding, reasoning and decision-making.", []),
    ("2026", 5, "single", "Image analysis belongs to mid-level computer vision. Which of the following elements does "
     "NOT belong to image analysis?", ["Edge", "Scene", "Orientation", "Texture"], "B",
     "Image analysis extracts and describes features and structure from raw pixels; edges, orientation and texture "
     "are local image features. A 'scene' is a higher-level, holistic understanding of the image content, which is a "
     "high-level vision task.", []),
    ("2026", 6, "single", "Which of the following is NOT a Huawei Ascend chip series?",
     ["Ascend-Tiny", "Ascend-Mini", "Ascend-Middle", "Ascend-Max"], "C",
     "When Huawei announced its full-stack AI solution in 2018, it named five Ascend series: Ascend-Max, Ascend-Mini, "
     "Ascend-Lite, Ascend-Tiny and Ascend-Nano. 'Ascend-Middle' is not one of them. (Answer keys disagree. Other "
     "view, CSDN post: \"Ascend-Tiny\".)", ["disputed"]),
    ("2026", 7, "single", "Which of the following practical scenarios can be implemented with the Huawei Cloud text "
     "recognition (OCR) service?", ["Finding stolen images", "Unmanned checkout", "Financial reimbursement",
                                     "Sentiment analysis of car reviews"], "C",
     "OCR turns text in images, scans or PDFs into editable text, so it can read key fields such as amount, date and "
     "tax number from invoices for reimbursement. Finding stolen images uses image similarity, unmanned checkout uses "
     "computer vision product recognition, and review sentiment analysis is NLP.", []),
    ("2026", 8, "single", "In 2018, Huawei launched its full-stack, all-scenario AI solution. Which product in this "
     "solution provides AI framework capabilities?", ["Application enablement", "MindSpore", "CANN", "Ascend"], "B",
     "MindSpore is Huawei's all-scenario AI computing framework for developing, training and deploying models. CANN is "
     "the chip operator library and compute engine, Ascend is the AI processor, and application enablement is the "
     "upper-layer platform for industries.", []),
    ("2026", 9, "single", "Natural language processing can be divided into basic algorithms, language understanding "
     "and language generation. Which of the following does NOT belong to language generation?",
     ["Text summarization", "Machine translation", "Text sentiment classification", "Text generation"], "C",
     "Language generation produces natural-language text (summaries, translations, generated text). Sentiment "
     "classification analyses the attitude of existing text, which is language understanding.", []),
    ("2026", 10, "single", "Which of the following statements about the challenges of putting AI into practice is "
     "INCORRECT?", ["Results are predictably stable and reliable", "Algorithms can be biased",
                    "Complex business scenarios are hard to understand",
                    "Data privacy and model privacy must be protected"], "A",
     "Model decisions, especially in deep learning, are often a 'black box', and outputs can become unstable because "
     "of data distribution changes or adversarial attacks. So 'results are predictably stable and reliable' is the "
     "opposite of reality; bias, complex scenarios and privacy are all recognized challenges.", []),
    ("2026", 11, "single", "Background noise and poor microphone quality affect which AI application?",
     ["Computer vision", "Natural language processing", "Speech interaction", "Recommendation system"], "C",
     "Noise and poor microphones directly degrade audio capture, which speech interaction (speech recognition, "
     "wake-up and so on) depends on. Computer vision, NLP and recommendation systems do not rely on audio capture "
     "quality.", []),
    ("2026", 12, "single", "Which of the following statements about ModelArts ExeML (automatic learning) is "
     "INCORRECT?", ["ExeML automatically designs, tunes, trains, compresses and deploys models based on labeled data",
                    "Developers need professional development skills and coding ability",
                    "ExeML automatically searches for the best neural network architecture and hyperparameters, and "
                    "performs data augmentation automatically",
                    "ExeML requires no coding or parameter tuning by the user"], "B",
     "ExeML lowers the barrier to AI development: you can train and deploy a model by labeling data and configuring a "
     "task, without deep algorithm or coding skills. So saying it requires professional coding ability is wrong; the "
     "other statements describe ExeML correctly.", []),
    ("2026", 13, "single", "ModelArts can label image data online. Which of the following is NOT a labeling feature?",
     ["Number of bounding boxes", "Bounding box size", "Bounding box aspect ratio", "Bounding box color"], "D",
     "The number, size and aspect ratio of bounding boxes describe the labeled objects and help analyse a dataset. "
     "Box color is only a display setting of the labeling tool.", []),
    ("2026", 14, "single", "Language understanding and language generation belong to which stage of AI?",
     ["Cognitive intelligence", "Perceptual intelligence", "Arithmetic intelligence", "Computational intelligence"],
     "A", "Understanding and generating language involve deep comprehension, reasoning and creative expression, which "
     "is cognitive intelligence. Perceptual intelligence recognizes sensory input such as images and speech; "
     "computational intelligence is about computing and storage.", []),
    ("2026", 15, "single", "If a model also gives correct outputs for unseen data that follows the same pattern, it "
     "generalizes well. Evaluating generalization requires a test dataset. Which of the following methods must NOT be "
     "used to build the test data?",
     ["Take part of the training data that has already been used as the test dataset",
      "Split the training set and test set before training starts, and use that test set for evaluation",
      "Collect an additional dataset close to the application scenario as the test dataset",
      "After the AI application goes live, legally and compliantly collect real scenario data through the business "
      "back end as the test dataset"], "A",
     "Test data must be fully independent of the training data. Re-using data the model has already seen during "
     "training leaks information and cannot show how well the model generalizes. Splitting beforehand, or collecting "
     "new scenario data, both give independent test data.", []),
    ("2026", 16, "single", "An application deployment scenario has high data throughput and requires the lowest "
     "possible inference latency. Which service type is most suitable?",
     ["Batch inference", "Edge service", "Online (real-time) service", "On-device inference"], "C",
     "An online (real-time) service runs in the cloud behind an API, handles many concurrent requests and returns "
     "results quickly, so it suits high-throughput, low-latency inference. Batch inference does not focus on latency, "
     "and edge or on-device inference cannot match the cloud's throughput at scale.", []),
    ("2026", 17, "single", "Which of the following statements about the ModelArts model repository is INCORRECT?",
     ["It supports publishing AI algorithms as inference services in Docker image form, protecting third-party model "
      "assets",
      "It supports publishing algorithms directly as inference services from model files, making model launch more "
      "flexible and efficient",
      "It does not support importing external models into ModelArts",
      "It supports independent maintenance and upgrades of different AI models"], "C",
     "The ModelArts model repository manages the full model lifecycle and supports importing external models trained "
     "with frameworks such as TensorFlow, PyTorch and MindSpore. So 'does not support importing external models' is "
     "wrong.", []),
    ("2026", 18, "single", "Huawei Cloud Natural Language Processing can apply syntactic analysis to massive amounts "
     "of text to quickly find the hot topics users care about. What is this application scenario called?",
     ["Semantic matching", "Information extraction", "Fine-grained sentiment analysis", "Hot-word mining"], "D",
     "Finding frequent, new or key terms in large volumes of text to reveal what users care about is hot-word mining. "
     "Semantic matching compares text similarity, information extraction pulls out structured data, and fine-grained "
     "sentiment analysis rates opinions on specific aspects.", []),
    ("2026", 19, "single", "AI adoption faces many challenges. Which of the following descriptions of data challenges "
     "is INCORRECT?", ["Poor data quality", "Low labeling cost", "Multi-source heterogeneous data",
                       "High data compliance requirements"], "B",
     "Large-scale, high-quality labeling usually takes a lot of people and time, so labeling cost is high, not low. "
     "Poor quality, heterogeneous sources and compliance requirements are all real data challenges.", []),
    ("2026", 20, "multi", "Which of the following functions belong to language understanding in natural language "
     "processing?", ["Text classification", "Word segmentation", "Sentiment analysis", "Intent recognition"], "ACD",
     "Language understanding analyses meaning, intent and sentiment: text classification, sentiment analysis and "
     "intent recognition. Word segmentation is a basic text-processing step rather than language understanding.", []),
    # Same question as the Huawei Practice Exam; wording kept identical so the build merges them.
    ("2026", 21, "multi", "Which of the following technologies can be used for edge model optimization?",
     ["Selection of a more appropriate optimizer", "Network distillation", "Model pruning", "Model quantization"],
     "BCD", "Edge optimization shrinks models for resource-limited devices: distillation moves knowledge into a smaller "
     "model, pruning removes unimportant parameters, and quantization lowers numeric precision. Choosing an optimizer "
     "is a training-stage decision.", []),
    ("2026", 22, "multi", "Which of the following steps are included in the text recognition (OCR) service process?",
     ["Image input", "Structured information review", "Structured information extraction", "Text localization"],
     "ABCD", "The OCR process covers image input, text localization (finding where text is), structured information "
     "extraction, and structured information review (checking the extracted data).", []),
    ("2026", 23, "multi", "Which of the following are typical computer vision application scenarios?",
     ["Semantic segmentation", "Image search", "Vehicle detection", "Chat conversation"], "ABC",
     "Semantic segmentation, image search and vehicle detection analyse images or video. Chat conversation belongs to "
     "natural language processing.", []),
    ("2026", 24, "multi", "Which application scenarios does the Huawei Cloud Image Recognition API service include?",
     ["Scene analysis", "Image tagging", "Object detection", "Smart album"], "ACD",
     "According to the CSDN post, Image Recognition covers scene analysis, object detection and smart albums. (Answer "
     "keys disagree. Other view: the post's own explanation also lists image tagging as an Image Recognition "
     "feature.)", ["disputed"]),
]


def main() -> None:
    records = []
    for post, num, qtype, stem, options, answer, explanation, flags in QUESTIONS:
        texts = [answer] if qtype == "tf" else [options[ord(c) - 65] for c in answer]
        records.append({"file": f"csdn{post}-Q{num}", "type": qtype, "qnum": num, "stem": stem, "options": options,
                        "answer_letters": answer, "answer_texts": texts, "explanation": explanation,
                        "ref": f"CSDN {post} post, Q{num}: {URL[post]}", "flags": flags})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(records, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"records={len(records)} -> {OUT}")


if __name__ == "__main__":
    main()
