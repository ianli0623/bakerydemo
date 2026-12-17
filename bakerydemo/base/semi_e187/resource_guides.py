"""Editable content from the user's participation-guide reference image.

The English copy is a corresponding translation, not an official standards text.
"""

GUIDES = {
    "zh-hant": {
        "heading": "參與體系與指引指南",
        "cards": [
            (
                "如何成為驗證機構",
                "須具備 ISO/IEC 17065 認證資格，並通過管理委員會對半導體資安技術能力、人員公正性與稽核審查能力之嚴格評估。",
                "",
            ),
            (
                "如何成為實驗室",
                "需通過 ISO/IEC 17025 認證，具備符合 SEMI E187 四大構面檢測設備與專職測試人員，並完成比對試驗與能力認可。",
                "",
            ),
            (
                "如何申請驗證",
                "設備商下載申請文件包、準備資安聲明文件（BSOM/SBOM），選擇授權實驗室完成測試後，向驗證機構提出正式審查程序。",
                "查看廠商驗證申請指南 ↓",
            ),
        ],
    },
    "en": {
        "heading": "Scheme Participation and Application Guide",
        "cards": [
            (
                "How to Become a Certification Body",
                "Must hold ISO/IEC 17065 accreditation and pass the Management Committee's rigorous assessment of semiconductor cybersecurity technical competence, personnel impartiality, and audit and review capabilities.",
                "",
            ),
            (
                "How to Become a Laboratory",
                "Must hold ISO/IEC 17025 accreditation, have equipment and dedicated test personnel for the four SEMI E187 domains, and complete comparison testing and competence recognition.",
                "",
            ),
            (
                "How to Apply for Certification",
                "Equipment vendors download the application package, prepare cybersecurity declaration documents (BSOM/SBOM), select an authorized laboratory for testing, and then submit a formal review application to a certification body.",
                "View the Vendor Certification Application Guide ↓",
            ),
        ],
    },
}


def guide_value(language, page_id, card_date):
    content = GUIDES[language]
    return {
        "heading": content["heading"],
        "eyebrow": "",
        "introduction": "",
        "display_mode": "cards",
        "content_source": "local",
        "resource_section": "technical",
        "layout": "three",
        "cards": [
            {
                "number": "",
                "date": card_date.isoformat(),
                "eyebrow": "",
                "title": title,
                "summary": summary,
                "link": {
                    "label": label,
                    "internal_page": page_id if index == 2 else None,
                    "external_url": "",
                    "fragment": "vendor-process" if index == 2 else "",
                },
            }
            for index, (title, summary, label) in enumerate(content["cards"])
        ],
    }
