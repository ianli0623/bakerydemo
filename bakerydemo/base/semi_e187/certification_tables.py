"""Editable initial table snapshot from ACW, verified on 2026-12-02."""

from copy import deepcopy

SOURCE_URL = "https://www.acw.org.tw/Certification/Default.aspx?subID=1069"

LAB_ROWS = [
    {
        "accreditation_number": "4413",
        "accreditation_url": "https://accreditation.taftw.org.tw/taf/public/basic/viewApplyItems.action?language=ZH_TW&unitNo=4413",
        "organization": "財團法人工業技術研究院",
        "unit_name": "智能設備測試驗證實驗室",
        "valid_from": "2026-02-11",
        "valid_until": "2029-02-10",
        "contact": "周俊宏",
        "phones": ["03-5919146"],
        "email": "bensonchou@itri.org.tw",
    },
    {
        "accreditation_number": "3467",
        "accreditation_url": "https://accreditation.taftw.org.tw/taf/public/basic/viewApplyItems.action?unitNo=3467",
        "organization": "財團法人資訊工業策進會",
        "unit_name": "資通訊安全暨軟體品質測試實驗室",
        "valid_from": "2024-04-09",
        "valid_until": "2027-04-08",
        "contact": "賴怡伶",
        "phones": ["02-6607-3297", "02-6607-3298"],
        "email": "alicialai@iii.org.tw",
    },
]


def certification_tables(language_code):
    english = language_code == "en"
    rows = deepcopy(LAB_ROWS)
    if english:
        rows[0].update(
            organization="Industrial Technology Research Institute",
            unit_name="Intelligent Device Testing and Certification Laboratory",
            contact="Chun Hung Chou",
        )
        rows[1].update(
            organization="Institute for Information Industry",
            unit_name="Cybersecurity Assessment and InfoComm Software Quality Assurance Laboratory",
            contact="Alicia Lai",
        )
    return [
        {
            "kind": "bodies",
            "heading": "Approved Certification Bodies" if english else "合格驗證機構",
            "anchor_id": "qualified-bodies",
            "rows": [],
        },
        {
            "kind": "labs",
            "heading": "Approved Testing Laboratories" if english else "合格檢測實驗室",
            "anchor_id": "qualified-labs",
            "rows": rows,
        },
    ]
