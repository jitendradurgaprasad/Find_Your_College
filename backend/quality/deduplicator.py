from typing import List, Dict, Any
import re

class Deduplicator:
    @staticmethod
    def deduplicate_courses(courses: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Deduplicates academic programs by normalized name and degree type,
        merging richer tuition fees and syllabus URLs, with filled fee cards sorted first.
        """
        unique: Dict[str, Dict[str, Any]] = {}
        for c in courses:
            norm_name = re.sub(r"[^a-zA-Z0-9]", "", c.get("name", "").lower())
            deg = (c.get("degree_type") or "").lower().strip()
            key = f"{norm_name}_{deg}"

            if key not in unique:
                unique[key] = dict(c)
            else:
                curr = unique[key]
                # Merge richer tuition fees
                c_fee = c.get("tuition_fees_annual")
                curr_fee = curr.get("tuition_fees_annual")
                if (not curr_fee or "refer" in str(curr_fee).lower()) and c_fee and "refer" not in str(c_fee).lower():
                    curr["tuition_fees_annual"] = c_fee

                # Merge specialization
                if not curr.get("specialization") and c.get("specialization"):
                    curr["specialization"] = c.get("specialization")

                # Merge duration
                if not curr.get("duration_years") and c.get("duration_years"):
                    curr["duration_years"] = c.get("duration_years")

                # Merge syllabus & curriculum URLs
                if not curr.get("syllabus_url") and c.get("syllabus_url"):
                    curr["syllabus_url"] = c.get("syllabus_url")
                if not curr.get("curriculum_url") and c.get("curriculum_url"):
                    curr["curriculum_url"] = c.get("curriculum_url")

        res = list(unique.values())
        # Filled fee cards first, non-duplicate empty cards last
        res.sort(key=lambda x: (
            0 if (x.get("tuition_fees_annual") and "refer" not in str(x.get("tuition_fees_annual")).lower()) else 1,
            x.get("degree_type", ""),
            x.get("name", "")
        ))
        return res

    @staticmethod
    def deduplicate_scholarships(scholarships: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Deduplicates scholarships by normalized name, merging richer award amounts and eligibility,
        with filled amount cards sorted first and empty cards placed at the end.
        """
        unique: Dict[str, Dict[str, Any]] = {}
        for s in scholarships:
            norm_name = re.sub(r"[^a-zA-Z0-9]", "", s.get("name", "").lower())
            if not norm_name:
                continue

            if norm_name not in unique:
                unique[norm_name] = dict(s)
            else:
                curr = unique[norm_name]
                s_amt = s.get("scholarship_amount")
                curr_amt = curr.get("scholarship_amount")

                # Merge richer scholarship amount
                if (not curr_amt or "as per" in str(curr_amt).lower()) and s_amt and "as per" not in str(s_amt).lower():
                    curr["scholarship_amount"] = s_amt

                # Merge description if longer
                if len(str(s.get("description", ""))) > len(str(curr.get("description", ""))):
                    curr["description"] = s.get("description")

                # Merge flags
                if s.get("is_merit_based"):
                    curr["is_merit_based"] = True
                if s.get("is_need_based"):
                    curr["is_need_based"] = True
                if s.get("is_international"):
                    curr["is_international"] = True

        res = list(unique.values())
        # Place cards with verified amount FIRST, empty/generic cards LAST
        res.sort(key=lambda x: (
            0 if (x.get("scholarship_amount") and str(x.get("scholarship_amount")).strip() and "as per" not in str(x.get("scholarship_amount")).lower()) else 1,
            x.get("name", "")
        ))
        return res

    @staticmethod
    def deduplicate_admissions(admissions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Deduplicates admission announcements by academic year and category (UG/PG/PhD/General),
        preserving only the most informative and substantiated records.
        """
        groups: Dict[str, List[Dict[str, Any]]] = {}

        for a in admissions:
            year = a.get("academic_year", "2026-2027")
            title = (a.get("title") or "General").lower()

            # Categorize title
            if "phd" in title or "ph.d" in title:
                cat = "PHD"
            elif "postgraduate" in title or "pg" in title:
                cat = "PG"
            elif "undergraduate" in title or "ug" in title:
                cat = "UG"
            else:
                cat = "GENERAL"

            group_key = f"{year}_{cat}"
            if group_key not in groups:
                groups[group_key] = []
            groups[group_key].append(a)

        def score_admission(adm: Dict[str, Any]) -> int:
            pts = 0
            if adm.get("admission_status") in ("OPEN", "CLOSED", "UPCOMING", "ONGOING"):
                pts += 10
            if adm.get("application_fee"):
                pts += 5
            if adm.get("entrance_exams") and "Merit-based /" not in adm.get("entrance_exams"):
                pts += 5
            if "deadline" in str(adm.get("source_evidence", "")).lower():
                pts += 6
            if "admission" in str(adm.get("source_url", "")).lower():
                pts += 3
            return pts

        deduped = []
        for group_key, items in groups.items():
            best_item = max(items, key=score_admission)
            deduped.append(best_item)

        # Sort: Open/Ongoing admissions first
        deduped.sort(key=lambda a: (0 if a.get("admission_status") in ("OPEN", "ONGOING") else 1, a.get("academic_year", "")))
        return deduped

    @staticmethod
    def deduplicate_faculty(faculty_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Deduplicates faculty members by official email or normalized name,
        merging qualifications and designations, with filled profile cards sorted first.
        """
        unique: Dict[str, Dict[str, Any]] = {}
        for f in faculty_list:
            norm_name = re.sub(r"[^a-zA-Z]", "", f.get("name", "").lower())
            email = (f.get("official_email") or "").lower().strip()
            key = email if email else norm_name
            if not key:
                continue

            if key not in unique:
                unique[key] = dict(f)
            else:
                curr = unique[key]
                if not curr.get("official_email") and email:
                    curr["official_email"] = email
                if not curr.get("qualifications") and f.get("qualifications"):
                    curr["qualifications"] = f.get("qualifications")
                if not curr.get("specialization") and f.get("specialization"):
                    curr["specialization"] = f.get("specialization")
                if not curr.get("designation") and f.get("designation"):
                    curr["designation"] = f.get("designation")
                if not curr.get("profile_url") and f.get("profile_url"):
                    curr["profile_url"] = f.get("profile_url")

        res = list(unique.values())
        # Sort: faculty with email, qualifications, or profile link first
        res.sort(key=lambda x: (
            0 if (x.get("official_email") or x.get("qualifications")) else 1,
            x.get("name", "")
        ))
        return res

    @staticmethod
    def deduplicate_departments(departments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        unique: Dict[str, Dict[str, Any]] = {}
        for d in departments:
            norm = re.sub(r"[^a-zA-Z0-9]", "", d.get("name", "").lower())
            if not norm:
                continue
            if norm not in unique:
                unique[norm] = dict(d)
            else:
                curr = unique[norm]
                if not curr.get("head_of_department") and d.get("head_of_department"):
                    curr["head_of_department"] = d.get("head_of_department")
                if not curr.get("description") and d.get("description"):
                    curr["description"] = d.get("description")
        return list(unique.values())

    @staticmethod
    def deduplicate_placements(placements: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        unique: Dict[str, Dict[str, Any]] = {}
        for pl in placements:
            yr = pl.get("academic_year", "2025-2026")
            if yr not in unique or pl.get("placement_percentage") or pl.get("highest_package"):
                unique[yr] = pl
        return list(unique.values())

    @staticmethod
    def deduplicate_contacts(contacts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        unique: Dict[str, Dict[str, Any]] = {}
        for c in contacts:
            key = (
                re.sub(r"[^a-zA-Z0-9]", "", c.get("office_name", "").lower()),
                re.sub(r"[^0-9]", "", c.get("phone", "") or ""),
                (c.get("email") or "").lower().strip()
            )
            if key not in unique:
                unique[key] = c
        return list(unique.values())
