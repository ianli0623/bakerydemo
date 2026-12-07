from django.utils.html import format_html_join

SCHEME_SLUG = "certification-scheme"
# English Introduction reference:
# https://www.acw.org.tw/Certification/Default.aspx?subID=1070

# Initial content supplied in the customer's reference image. Editors can change
# the resulting StandardPages; this catalog is only used when creating a page.
SCHEME_CONTENT = {
    "zh-hant": {
        "title": "驗證制度說明",
        "heading": "SEMI E187 半導體設備資安標準認驗證制度",
        "paragraphs": (
            "SEMI E187 半導體設備資安標準認驗證制度，由數位發展部數位產業署與 SEMI 共同推動，"
            "依循 ISO/IEC 17025 與 ISO/IEC 17065 國際標準，建立具第三方公正性之驗證架構及管理機制，"
            "旨在建構一套具一致性、公信力且可國際接軌之半導體設備資安認驗證制度，"
            "作為全球半導體供應鏈推動設備資安治理的重要基礎。",
            "本制度以設備型號作為驗證單位，驗證範疇聚焦於作業系統支援、網路安全、端點防護及安全監控"
            "等四大面向，確保智慧製造設備於出廠時即具備基礎資安防護能力（Secure by Design）。",
            "透過這套標準化且可驗證之共同語言，設備製造商、晶圓廠與供應鏈夥伴得以有效降低設備資安風險，"
            "提升智慧製造環境之安全性與營運韌性，並強化全球半導體供應鏈之信任基礎。",
        ),
    },
    "en": {
        "title": "Certification Scheme",
        "heading": "Introduction to the SEMI E187 Cybersecurity Certification Scheme",
        "paragraphs": (
            "The SEMI E187 Semiconductor Equipment Cybersecurity Certification Scheme is jointly promoted by the "
            "Administration for Digital Industries (ADI), Ministry of Digital Affairs, and SEMI. Based on the "
            "international standards ISO/IEC 17025 and ISO/IEC 17065, the scheme establishes a third-party certification "
            "framework and management mechanism with impartiality and credibility. It aims to build a consistent, "
            "trustworthy, and internationally aligned cybersecurity certification scheme for semiconductor equipment, "
            "serving as an important foundation for cybersecurity governance across the global semiconductor supply chain.",
            "The scheme adopts equipment models as the unit of certification. Its certification scope focuses on four "
            "key areas: operating system support, network security, endpoint protection, and security monitoring, "
            "ensuring that smart manufacturing equipment possesses fundamental cybersecurity protection capabilities at the "
            'time of shipment ("Secure by Design").',
            "Through this standardized and verifiable common language, equipment manufacturers, semiconductor fabs, "
            "and supply chain partners can effectively reduce cybersecurity risks, enhance the security and operational "
            "resilience of smart manufacturing environments, and strengthen the trust foundation of the global "
            "semiconductor supply chain.",
        ),
    },
}


def scheme_body(language_code):
    content = SCHEME_CONTENT[language_code]
    return str(format_html_join("", "<p>{}</p>", ((p,) for p in content["paragraphs"])))
