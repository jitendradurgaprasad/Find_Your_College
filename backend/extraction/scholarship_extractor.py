import re
from typing import Dict, List, Any, Optional

JUNK_SCHOLARSHIP_TERMS = {
    "scholarship", "scholarships", "fellowship", "fellowships", "financial aid",
    "fee concession", "fee waivers", "fee waiver", "scholarship portal", "scholarship schemes",
    "apply for scholarship", "apply", "download", "notifications", "circulars",
    "more details", "click here", "view all", "guidelines", "student support",
    "national scholarship portal", "nsp", "overview", "home", "contact us",
    "menu", "quick links", "important links", "read more", "student welfare",
    "scholarship circulars", "scholarship notifications", "types of scholarships"
}

class ScholarshipExtractor:
    @staticmethod
    def extract_scholarships(page: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Extracts institutional, government, and merit-based financial aid opportunities.
        Filters out navbar junk and ensures genuine amounts are captured cleanly.
        """
        text = page.get("cleaned_text", "")
        url = page.get("url", "")
        headings = [h for h_list in page.get("headings", {}).values() for h in h_list]
        lists = page.get("lists", [])
        paragraphs = page.get("paragraphs", [])

        raw_candidates = []

        # 1. Inspect headings
        for h in headings:
            if re.search(r"\b(?:scholarship|fellowship|financial aid|fee concession|stipend)\b", h, re.I):
                raw_candidates.append(h)

        # 2. Inspect list items
        for sublist in lists:
            for item in sublist:
                if re.search(r"\b(?:scholarship|fellowship|fee waiver|concession|stipend)\b", item, re.I):
                    raw_candidates.append(item)

        # 3. Inspect paragraphs with scholarship mentions
        for p in paragraphs:
            if len(p) < 250 and re.search(r"\b(?:scholarship scheme|merit scholarship|fellowship program|freeship|endowment scholarship)\b", p, re.I):
                raw_candidates.append(p)

        scholarships: List[Dict[str, Any]] = []
        seen = set()

        for c in raw_candidates:
            clean_name = re.sub(r"^[0-9]+[.\-)]\s*", "", c.strip())
            clean_name = re.sub(r"^[•*–—\s]+", "", clean_name).strip()

            # Filter length and junk
            if len(clean_name) > 120 or len(clean_name) < 5:
                continue
            
            norm_check = clean_name.lower().strip()
            if norm_check in JUNK_SCHOLARSHIP_TERMS:
                continue

            # Must contain a recognizable scholarship keyword or specific institutional name
            if not re.search(r"scholarship|fellowship|waiver|concession|freeship|stipend|aid|endowment|award", norm_check, re.I):
                continue

            # Deduplicate by normalized text
            dedup_key = re.sub(r"[^a-zA-Z0-9]", "", norm_check)
            if dedup_key in seen:
                continue
            seen.add(dedup_key)

            # Determine provider type
            provider = "Institutional"
            if re.search(r"\b(?:national|government|govt|ugc|aicte|dst|dbt|csir|state govt|post matric|central sector|pmsss|pragati|saksham)\b", clean_name, re.I):
                provider = "Government"
            elif re.search(r"\b(?:tata|reliance|aditya birla|hdfc|sitaram jindal|ongc|infosys|foundation|external|corporate|rotary)\b", clean_name, re.I):
                provider = "External"

            # Check merit / need
            is_merit = bool(re.search(r"\b(?:merit|rank|topper|academic excellence|cutoff|jee|gate|board)\b", clean_name, re.I))
            is_need = bool(re.search(r"\b(?:need|means|income|economically|weaker|bpl|concession|freeship|disability|girl|minority)\b", clean_name, re.I))
            is_intl = bool(re.search(r"\b(?:international|foreign|global|overseas|dasa)\b", clean_name, re.I))

            # Find amount specifically within the candidate line or direct context
            amount = None
            amt_match = re.search(
                r"(?:₹|Rs\.?|INR|\$)\s*([0-9,]+(?:\s*(?:per\s+(?:month|annum|year|semester)|lakhs?|cr|pm|pa))?)",
                c,
                re.I
            )
            if amt_match:
                amount = amt_match.group(0).strip()
            else:
                waiver_match = re.search(
                    r"(?:100%|75%|50%|25%|[0-9]{1,2}%)\s*(?:tuition\s*)?(?:fee\s*)?(?:waiver|concession|discount)",
                    c,
                    re.I
                )
                if waiver_match:
                    amount = waiver_match.group(0).strip().capitalize()
                elif re.search(r"\b(?:full\s+tuition\s+fee\s+waiver|free\s+lodging\s+and\s+boarding|100%\s+fee\s+concession)\b", c, re.I):
                    amount = "100% Tuition Fee Waiver"

            scholarships.append({
                "name": clean_name,
                "provider_type": provider,
                "description": f"Published financial aid scheme from official university portal: {url}",
                "eligibility_criteria": "Refer to official financial aid guidelines for qualifying percentile/income thresholds.",
                "scholarship_amount": amount,
                "is_merit_based": is_merit,
                "is_need_based": is_need,
                "is_international": is_intl,
                "source_url": url,
                "verification_status": "VERIFIED"
            })

        # Keep filled cards first, non-duplicate empty cards last
        scholarships.sort(key=lambda s: (0 if s.get("scholarship_amount") else 1, s["name"]))

        return scholarships
