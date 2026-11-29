import re
import json
import time
from datetime import date
import streamlit as st
from pypdf import PdfReader
from google import genai

st.set_page_config(page_title="ClaimCheck for Patent Attorneys", page_icon="⚖️", layout="wide")

# =====================================================================
# SETTINGS YOU MAY WANT TO CHANGE
# =====================================================================
MODEL = "gemini-3.8-flash"

SUPPORT_URL = "https://buymeacoffee.com/vishnumenoc"          # tips (any amount)
PRO_URL = "https://buymeacoffee.com/vishnumenoc/e/604147"     # 6-week Pro shop item
FEEDBACK_URL = "https://forms.gle/T4ChooFoRWPUQiZt5"          # Google Form
CONTACT_EMAIL = "vishnuvmenon44@gmail.com"

# Optional background photo. Leave empty for the built-in drawing-sheet grid.
# If you add one, paste a direct image link (ending in .jpg or .png) between the quotes.
BG_IMAGE_URL = ""

FREE_CHAR_LIMIT = 8000     # free version reads about the first 3 pages
PRO_CHAR_LIMIT = 60000     # Pro reads the whole document

# =====================================================================
# LOOK AND FEEL: black and gold on a patent drawing sheet
# =====================================================================
CSS = (
    "<style>"
    "@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600;700&family=Poppins:wght@300;400;500;600&display=swap');"
    # page background: drawing-sheet grid
    ".stApp{background-color:#F6F7F9;"
    "background-image:radial-gradient(circle at 8% 4%,rgba(201,162,39,0.16),transparent 34%),"
    "linear-gradient(rgba(16,42,67,0.055) 1px,transparent 1px),"
    "linear-gradient(90deg,rgba(16,42,67,0.055) 1px,transparent 1px);"
    "background-size:auto,28px 28px,28px 28px;}"
    "header[data-testid='stHeader']{background:transparent;}"
    ".block-container{padding-top:1.4rem;max-width:1150px;}"
    "html,body,[class*='st-']{font-family:'Poppins',sans-serif;}"
    # hero
    ".hero{background:#0E0E0E;border:1px solid #C9A227;border-radius:18px;padding:32px 38px;"
    "display:flex;align-items:center;justify-content:space-between;gap:24px;margin-bottom:22px;"
    "box-shadow:0 10px 28px rgba(0,0,0,0.28);}"
    ".hero-text{max-width:640px;}"
    ".badge{display:inline-block;background:#C9A227;color:#111;font-weight:600;font-size:0.8rem;"
    "padding:4px 13px;border-radius:20px;margin-bottom:14px;}"
    ".title{font-family:'Playfair Display',Georgia,serif;font-weight:700;font-size:2.6rem;line-height:1.12;"
    "margin:0 0 12px 0;padding:0;color:#F5E6B3;}"
    ".sub{color:#D9D2BC;margin:0 0 18px 0;padding:0;font-size:1.02rem;line-height:1.65;font-weight:300;}"
    ".pills{display:flex;gap:10px;flex-wrap:wrap;}"
    ".pill{display:inline-block;padding:9px 18px;border-radius:30px;font-weight:600;font-size:0.92rem;"
    "text-decoration:none !important;border:1px solid #C9A227;}"
    ".pill.solid{background:#C9A227;color:#111 !important;}"
    ".pill.ghost{background:transparent;color:#F5E6B3 !important;}"
    # tab chooser
    ".pick{font-family:'Playfair Display',Georgia,serif;font-size:1.35rem;font-weight:600;color:#0E0E0E;margin:6px 0 2px 0;}"
    ".pick-sub{color:#55607A;font-size:0.92rem;margin:0 0 10px 0;}"
    "div[data-baseweb='tab-list']{gap:10px;background:#0E0E0E;padding:10px;border-radius:16px;"
    "border:1px solid #C9A227;margin-bottom:10px;}"
    "button[data-baseweb='tab']{background:rgba(255,255,255,0.07);border-radius:11px;padding:12px 20px;"
    "height:auto;border:1px solid transparent;}"
    "button[data-baseweb='tab'] *{color:#E9DFB8 !important;font-size:1.02rem;font-weight:600;margin:0;}"
    "button[data-baseweb='tab']:hover{border-color:#C9A227;}"
    "button[data-baseweb='tab'][aria-selected='true']{background:#C9A227;}"
    "button[data-baseweb='tab'][aria-selected='true'] *{color:#111 !important;}"
    "div[data-baseweb='tab-highlight'],div[data-baseweb='tab-border']{display:none;}"
    ".lead{color:#2B3445;font-size:1.02rem;margin:4px 0 12px 0;}"
    # inputs and buttons
    "textarea,input{background:#FFFFFF !important;}"
    ".stButton>button{background:#0E0E0E;color:#E6C34A;border:1px solid #C9A227;border-radius:10px;"
    "padding:0.55rem 1.4rem;font-weight:600;}"
    ".stButton>button:hover{background:#C9A227;color:#111;border:1px solid #C9A227;}"
    ".stLinkButton a,a[data-testid^='stBaseLinkButton']{background:#0E0E0E !important;color:#E6C34A !important;"
    "border:1px solid #C9A227 !important;border-radius:10px;font-weight:600;}"
    ".stLinkButton a:hover,a[data-testid^='stBaseLinkButton']:hover{background:#C9A227 !important;color:#111 !important;}"
    # Pro box and support box
    ".probox{background:#0E0E0E;border:1px solid #C9A227;border-radius:14px;padding:16px 18px;color:#F1E8C6;margin-bottom:8px;}"
    ".probox b{color:#F5E6B3;}"
    ".probox div{font-size:0.9rem;line-height:1.55;}"
    ".support{text-align:center;margin-top:34px;padding:24px 20px;border-radius:16px;background:#FFFFFF;"
    "border:1px solid #D9C98A;}"
    ".support h3{font-family:'Playfair Display',Georgia,serif;margin:0 0 8px 0;padding:0;color:#0E0E0E;font-size:1.5rem;}"
    ".support p{color:#3B4458;margin:0 auto 14px auto;max-width:640px;line-height:1.65;}"
    ".footer{text-align:center;color:#6B7280;font-size:0.82rem;margin-top:26px;}"
    ".fb{position:fixed;left:16px;bottom:16px;z-index:9999;background:#0E0E0E;color:#E6C34A !important;"
    "border:1px solid #C9A227;padding:10px 18px;border-radius:30px;font-weight:600;font-size:0.92rem;"
    "text-decoration:none !important;box-shadow:0 4px 14px rgba(0,0,0,0.3);}"
    "@media (max-width:760px){.hero{flex-direction:column;text-align:center;padding:26px 20px;}"
    ".title{font-size:2rem;}.pills{justify-content:center;}}"
    "</style>"
)

if BG_IMAGE_URL:
    CSS += (
        "<style>.stApp{background-image:linear-gradient(rgba(246,247,249,0.92),rgba(246,247,249,0.92)),"
        "url('" + BG_IMAGE_URL + "');background-size:cover;background-attachment:fixed;}</style>"
    )

# A patent-style drawing: a device with numbered parts, like a real patent figure
SVG = (
    "<svg width='230' height='150' viewBox='0 0 230 150' xmlns='http://www.w3.org/2000/svg'>"
    "<rect x='8' y='8' width='150' height='134' rx='6' fill='#F9F7EE' stroke='#C9A227' stroke-width='1.5'/>"
    "<rect x='34' y='42' width='98' height='62' rx='6' fill='none' stroke='#1A1A1A' stroke-width='2'/>"
    "<circle cx='62' cy='73' r='14' fill='none' stroke='#1A1A1A' stroke-width='2'/>"
    "<circle cx='62' cy='73' r='4' fill='#1A1A1A'/>"
    "<line x1='76' y1='73' x2='90' y2='73' stroke='#1A1A1A' stroke-width='2'/>"
    "<rect x='90' y='58' width='32' height='30' rx='3' fill='#EAD98F' stroke='#1A1A1A' stroke-width='2'/>"
    "<text x='83' y='128' font-size='11' font-family='Georgia,serif' font-style='italic' fill='#1A1A1A' text-anchor='middle'>Fig. 1</text>"
    "<path d='M128 46 L176 30' stroke='#B8901F' stroke-width='1.6' fill='none'/>"
    "<text x='182' y='34' font-size='15' font-family='Georgia,serif' fill='#E6C34A'>10</text>"
    "<path d='M54 61 L30 30' stroke='#B8901F' stroke-width='1.6' fill='none'/>"
    "<text x='16' y='28' font-size='15' font-family='Georgia,serif' fill='#8A6A12'>12</text>"
    "<path d='M122 80 L176 100' stroke='#B8901F' stroke-width='1.6' fill='none'/>"
    "<text x='182' y='106' font-size='15' font-family='Georgia,serif' fill='#E6C34A'>14</text>"
    "</svg>"
)

HERO = (
    "<div class='hero'><div class='hero-text'>"
    "<span class='badge'>Free while in beta</span>"
    "<div class='title'>ClaimCheck for patent attorneys</div>"
    "<p class='sub'>Check claims for antecedent basis and numeral errors, and get a clear summary of "
    "office actions and Indian FERs. Please use public patent text only while testing.</p>"
    "<div class='pills'>"
    "<a class='pill solid' href='" + PRO_URL + "' target='_blank' rel='noopener'>Get Pro: 6 weeks for &#36;3</a>"
    "<a class='pill ghost' href='" + SUPPORT_URL + "' target='_blank' rel='noopener'>Leave a tip</a>"
    "</div></div>" + SVG + "</div>"
)

FLOAT_FEEDBACK = "<a class='fb' href='" + FEEDBACK_URL + "' target='_blank' rel='noopener'>Feedback</a>"

st.markdown(CSS, unsafe_allow_html=True)
st.markdown(HERO, unsafe_allow_html=True)
st.markdown(FLOAT_FEEDBACK, unsafe_allow_html=True)

# =====================================================================
# CLAIM CHECKING LOGIC
# =====================================================================
STOP = set("""of to for in on at by with from and or that which wherein comprising
comprises having has is are be being configured coupled connected adapted operable
arranged positioned disposed mounted attached when while whereby so as than into
onto the a an said""".split())
PUNCT = set(";:,.()")


def split_claims(text):
    parts = re.split(r"(?m)^\s*(\d+)\s*[\.\)]\s*", text)
    claims = {}
    for i in range(1, len(parts) - 1, 2):
        claims[int(parts[i])] = parts[i + 1].strip()
    return claims


def check_claim(text, introduced):
    words = re.findall(r"[a-z0-9\-]+|[;:,.()]", text.lower())
    problems = []
    i = 0
    while i < len(words):
        w = words[i]
        if w in ("a", "an", "the", "said"):
            j = i + 1
            phrase = []
            while (j < len(words) and words[j] not in STOP
                   and words[j] not in PUNCT and len(phrase) < 3):
                phrase.append(words[j])
                j += 1
            if phrase:
                term = " ".join(phrase)
                if w in ("a", "an"):
                    introduced.add(term)
                else:
                    heads = {t.split()[-1] for t in introduced}
                    if not any(p in heads for p in phrase):
                        problems.append(f'"{w} {term}"')
            i = j
        else:
            i += 1
    return list(dict.fromkeys(problems))


# =====================================================================
# PRO ACCESS CODES  (kept in Streamlit Secrets, never in the code)
# Secrets format:  PRO_CODES = "anna-4821:2027-01-12,raj-7730:2027-01-20"
# Each code works until the date after the colon (year-month-day).
# =====================================================================
def load_codes():
    codes = {}
    try:
        raw = str(st.secrets.get("PRO_CODES", ""))
    except Exception:
        raw = ""
    for item in raw.split(","):
        if ":" in item:
            code, expiry = item.strip().split(":", 1)
            codes[code.strip()] = expiry.strip()
    return codes


def check_code(code):
    """Returns (is_pro, message). message is empty when there is nothing to say."""
    code = (code or "").strip()
    if not code:
        return False, ""
    expiry = load_codes().get(code)
    if expiry is None:
        return False, "This code is not recognised. Please check it and try again."
    try:
        if date.today() <= date.fromisoformat(expiry):
            return True, ""
    except ValueError:
        pass
    return False, "This code has expired."


# =====================================================================
# THE PAGE
# =====================================================================
st.markdown("<div class='pick'>Choose a tool</div>"
            "<div class='pick-sub'>Tap a tab below to switch between tools.</div>",
            unsafe_allow_html=True)

tab1, tab2, tab3, tab4 = st.tabs([
    "📝 Check claims",
    "🔢 Check numerals",
    "📄 Summarize office action",
    "🔒 Privacy",
])

with tab1:
    st.markdown("<p class='lead'>Paste your claims. ClaimCheck flags any \"the\" or \"said\" term that was never "
                "introduced with \"a\" or \"an\" (antecedent basis).</p>", unsafe_allow_html=True)
    claims_text = st.text_area("Claims (numbered 1., 2., 3. ...)", height=300, key="claims1")
    if st.button("Check claims"):
        claims = split_claims(claims_text)
        if not claims:
            st.error("I could not find numbered claims. Start each claim with 1. 2. 3.")
        all_terms = {}
        for n in sorted(claims):
            text = claims[n]
            m = re.search(r"claims?\s+(\d+)", text.lower())
            introduced = set(all_terms.get(int(m.group(1)), set())) if m else set()
            problems = check_claim(text, introduced)
            all_terms[n] = introduced
            if problems:
                st.warning(f"Claim {n}: possible antecedent basis problems: " + ", ".join(problems))
            else:
                st.success(f"Claim {n}: no problems found")

with tab2:
    st.markdown("<p class='lead'>Paste your claims and description. ClaimCheck matches the reference numerals "
                "and flags numbers that are missing or named two different ways.</p>", unsafe_allow_html=True)
    st.write("Numerals in the claims must be in brackets, like: housing (10)")
    claims_text2 = st.text_area("Claims", height=200, key="claims2")
    desc_text = st.text_area("Description", height=200, key="desc2")
    if st.button("Check numerals"):
        claim_nums = {}
        for m in re.finditer(r"([a-z][a-z\-]*)\s*\((\d+[a-z]?)\)", claims_text2.lower()):
            claim_nums.setdefault(m.group(2), set()).add(m.group(1))
        desc_nums = set(re.findall(r"\b(\d+[a-z]?)\b", desc_text.lower()))
        if not claim_nums:
            st.error("No numerals found in the claims. Write them in brackets, like: housing (10)")
        else:
            for num in sorted(claim_nums):
                names = ", ".join(sorted(claim_nums[num]))
                if num not in desc_nums:
                    st.warning(f"Numeral {num} ({names}) is in the claims but not in the description")
                else:
                    st.success(f"Numeral {num} ({names}) found in the description")
                if len(claim_nums[num]) > 1:
                    st.warning(f"Numeral {num} is named differently in the claims: {names}")

with tab3:
    st.markdown("<p class='lead'>Upload a USPTO office action or an Indian First Examination Report (FER) as a PDF. "
                "You get a short summary of the rejections and objections.</p>", unsafe_allow_html=True)
    st.warning("Please upload PUBLIC documents only. Free AI tiers may use inputs to improve their models.")

    left, right = st.columns([3, 2])
    with right:
        st.markdown(
            "<div class='probox'><b>Free and Pro</b>"
            "<div>Free: summarizes the first part of the document (about 3 pages).<br>"
            "Pro: summarizes the whole document, for 6 weeks.</div></div>",
            unsafe_allow_html=True,
        )
        st.link_button("Get Pro: 6 weeks for $3", PRO_URL, use_container_width=True)
        code_input = st.text_input("Already have a Pro code?", type="password", key="procode")
        is_pro, code_message = check_code(code_input)
        if code_message:
            st.error(code_message)
        elif is_pro:
            st.success("Pro is active. Your whole document will be summarized.")
    with left:
        pdf = st.file_uploader("Upload an office action or FER (PDF)", type="pdf")

    limit = PRO_CHAR_LIMIT if is_pro else FREE_CHAR_LIMIT

    if pdf and st.button("Summarize office action"):
        reader = PdfReader(pdf)
        text = "\n".join((p.extract_text() or "") for p in reader.pages)
        if len(text.strip()) < 200:
            st.error("I could not read text from this PDF. It may be a scanned image.")
        else:
            prompt = (
                "You are helping a patent attorney. Read this patent examination document "
                "(a USPTO office action or an Indian First Examination Report) and "
                "return ONLY JSON with this shape: "
                '{"application_number": "", "summary": "", '
                '"rejections": [{"type": "", "claims": "", "references": "", "reasoning": ""}], '
                '"objections": ["..."]}. '
                "In 'type' put the legal ground, such as 102, 103, 112, or the Indian Patents Act "
                "section (for example Section 3(k), 2(1)(ja), 10). "
                "All values must be plain strings. Use only what the examiner wrote. "
                "Do not invent anything and do not write arguments. "
                "Do not shorten or merge items. Keep every deadline or time limit, every numbered "
                "sub-point, and every requirement about copies, format, page or line numbers. "
                "Write each objection as one string that starts with its heading, for example "
                "'Power of Attorney: (1) ... (2) ...'. "
                "If something is missing, use an empty string.\n\n"
                "DOCUMENT TEXT:\n" + text[:limit]
            )
            data = None
            used_model = ""
            last_error = None
            client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])

            # Your main model first, then other available "flash" models as backups
            models = [MODEL]
            try:
                skip = ["image", "tts", "live", "audio", "embed", "robotics", "computer"]
                for m in client.models.list():
                    name = m.name.replace("models/", "")
                    actions = getattr(m, "supported_actions", None) or ["generateContent"]
                    if ("flash" in name and "generateContent" in actions
                            and not any(s in name for s in skip) and name not in models):
                        models.append(name)
            except Exception:
                pass
            models = models[:4]

            with st.spinner("Reading the document. If the AI is busy, this can take up to a minute..."):
                for round_number in range(2):
                    for model_name in models:
                        try:
                            resp = client.models.generate_content(
                                model=model_name,
                                contents=prompt,
                                config={"response_mime_type": "application/json"},
                            )
                            data = json.loads(resp.text)
                            used_model = model_name
                            break
                        except Exception as e:
                            last_error = e
                            continue
                    if data is not None:
                        break
                    time.sleep(5)

            if data is None:
                st.error("The AI service is busy or unavailable right now. "
                         "Please try again in a few minutes.")
                st.caption(f"Technical detail: {last_error}")
            else:
                if len(text) > limit:
                    if is_pro:
                        st.warning("This document is very long, so only the first part was analyzed. "
                                   "Check the original for anything later in the document.")
                    else:
                        st.info("Free version: only the first part of this document was summarized. "
                                "Pro summarizes the whole document.")
                        st.link_button("Get Pro: 6 weeks for $3", PRO_URL)
                st.subheader("Summary")
                st.write(data.get("application_number", ""))
                st.write(data.get("summary", ""))
                st.subheader("Rejections")
                st.table(data.get("rejections", []))
                st.subheader("Objections")
                for o in data.get("objections", []):
                    st.write("- " + str(o))
                st.caption(f"AI-generated using {used_model}. Always check against the original document.")
                with st.expander("Show the text the AI was given (to check against the summary)"):
                    st.text(text[:limit])
                st.link_button("Was this useful? Give feedback (3 minutes)", FEEDBACK_URL)

with tab4:
    st.subheader("Privacy Policy and Terms of Use")
    st.caption("Last updated: November 29, 2026")
    st.markdown("""
**ClaimCheck is in free beta. Please use public patent documents only. Do not enter or upload confidential, unpublished or client-privileged material.**

### 1. What this tool does
ClaimCheck helps check patent claims and summarize examination reports. It is a drafting aid only. It is not legal advice, and no attorney-client relationship is created by using it.

### 2. What happens to the text you enter
- **Check claims and Check numerals tabs:** your text is checked by rules inside this app. It is not sent to any AI service, and this app does not save it.
- **Summarize office action tab:** the text of the PDF you upload is sent to Google's Gemini API to produce the summary. During beta this uses a free service tier, under which Google may use inputs to improve its products. For this reason, upload only public documents.

### 3. What this app stores
- This app has no user accounts and does not save your pasted text, uploaded files or summaries.
- The hosting service (Streamlit Community Cloud) may keep standard technical logs and basic view counts.
- This app does not use advertising or tracking cookies of its own.

### 4. Feedback form
If you fill in the feedback form, your name, email, role, answers and any optional details you give are stored in Google Forms and a private Google Sheet. I use them only to improve ClaimCheck and to contact you if you have agreed to be contacted. I do not sell or share this information. I will quote your feedback, anonymously, only if you said yes to that on the form.

### 5. Pro access, tips and payments
- Tips and Pro purchases are processed through Buy Me a Coffee and its payment partner. This app never sees or stores your card details.
- When you buy Pro, I receive your name and email from Buy Me a Coffee so that I can send you an access code. I use them only for that and to contact you about ClaimCheck.
- A Pro access code works for 6 weeks from the date I send it. The code and its end date are kept in the app's private settings. The app does not record which documents you analyze.
- Before real client matters are supported, the AI step will move to a paid service whose terms say inputs are not used for training, and this policy will be updated.

### 6. Third parties
ClaimCheck relies on Streamlit (hosting), Google (Gemini API and Google Forms) and Buy Me a Coffee (tips and Pro purchases). Their own privacy policies apply to the data they handle.

### 7. Your choices
You can ask me to delete your feedback-form and purchase details at any time by email. If you uploaded something confidential by mistake, tell me at once so I can help you with next steps.

### 8. Accuracy and responsibility
Results can be wrong or incomplete, especially AI-generated summaries. Always check them against the original document. ClaimCheck is provided "as is" without warranty, and you are responsible for your own legal and filing decisions.

### 9. Changes
I may update this policy as the tool changes. The date at the top shows the latest version.

### 10. Contact
Questions or deletion requests: vishnuvmenon44@gmail.com
""")

# =====================================================================
# SUPPORT SECTION (shown under every tab)
# =====================================================================
st.markdown(
    "<div class='support'><h3>Did ClaimCheck save you time?</h3>"
    "<p>I'm a patent engineer building this on my own, and it is free while in beta. "
    "A tip of any amount (a suggested &#36;3) pays for the AI and keeps the tool improving. "
    "If you need whole documents summarized, Pro covers 6 weeks for &#36;3.</p></div>",
    unsafe_allow_html=True,
)
b1, b2 = st.columns(2)
with b1:
    st.link_button("Leave a tip, any amount", SUPPORT_URL, use_container_width=True)
with b2:
    st.link_button("Get Pro: 6 weeks for $3", PRO_URL, use_container_width=True)

st.markdown("<div class='footer'>ClaimCheck is a drafting aid, not legal advice. "
            "Always review results yourself.</div>", unsafe_allow_html=True)
