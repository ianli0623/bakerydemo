"""Initial editable FAQ content transcribed from the user's reference image.

English is a corresponding translation, not an official standards translation.
This catalog only seeds absent FAQ blocks and never updates editor changes.
"""

from django.utils.html import format_html_join


def answer_list(*items):
    return (
        "<ul>"
        + str(format_html_join("", "<li>{}</li>", ((s,) for s in items)))
        + "</ul>"
    )


FAQ_CONTENT = {
    "zh-hant": {
        "heading": "常見問題",
        "categories": [
            {
                "title": "綜合問題",
                "items": [
                    {
                        "question": "適用之設備",
                        "answer": answer_list(
                            "具備作業系統（Operating System），且可進行網路連線之設備。"
                        ),
                        "source": "以 SEMI E187 為基礎之半導體設備資安查核規範 §2.1",
                    },
                    {
                        "question": "最小驗證單位",
                        "answer": answer_list(
                            "設備型號，指由同一廠商所設計或生產，且於硬體架構、作業系統版本、系統軟體、"
                            "資安功能設計及預設安全組態上具有一致性之設備系列。"
                        ),
                        "source": "以 SEMI E187 為基礎之半導體設備資安查核規範 §2.2",
                    },
                    {
                        "question": "系列設備",
                        "answer": answer_list(
                            "以首次完成驗證之設備（主要設備）為基礎，在主要硬體架構、系統架構及資安功能設計"
                            "不變之前提下，因應不同製程需求或安裝環境而進行必要調整之類似型號設備。",
                            "可接受之差異如製程參數、設備外觀、緊急停機裝置或維修開口位置等，惟不得影響內部"
                            "工業電腦、系統參數設定、網路架構、資安功能及預設安全組態。",
                        ),
                        "source": "SEMI E187 半導體設備資安標準驗證作業管理規範 §1.4.5",
                    },
                ],
            },
            {
                "title": "驗證時程",
                "items": [
                    {
                        "question": "設備交期與客製化需求（Free Demo）如何因應驗證作業？",
                        "answer": answer_list(
                            "採型號驗證：同一設備型號完成驗證後，後續同型號設備無須逐台重複檢測，並由設備商"
                            "透過內部品質及組態管理確保一致性。",
                            "彈性安排檢測：得與實驗室協調利用廠內同型號後續機或 Demo 機進行檢測，或配合設備"
                            "組裝及測試時程分階段執行，降低對設備交期及產線運作之影響。",
                            "客製化差異管理：因應不同製程需求或安裝環境所進行之客製化調整，若未影響資安相關"
                            "架構、功能及安全組態，得依系列設備相關規定辦理。",
                        ),
                        "source": "",
                    }
                ],
            },
        ],
    },
    "en": {
        "heading": "Frequently Asked Questions",
        "categories": [
            {
                "title": "General Questions",
                "items": [
                    {
                        "question": "Applicable Equipment",
                        "answer": answer_list(
                            "Equipment that has an operating system and is capable of network connectivity."
                        ),
                        "source": "Cybersecurity Validation Criteria based on SEMI E187, §2.1",
                    },
                    {
                        "question": "Minimum Unit of Certification",
                        "answer": answer_list(
                            "An equipment model: a series of equipment designed or manufactured by the same vendor, "
                            "with consistent hardware architecture, operating system version, system software, "
                            "cybersecurity function design, and default security configuration."
                        ),
                        "source": "Cybersecurity Validation Criteria based on SEMI E187, §2.2",
                    },
                    {
                        "question": "Equipment Series",
                        "answer": answer_list(
                            "Similar equipment models based on the first certified equipment (the primary equipment), "
                            "with necessary adjustments for different process requirements or installation environments, "
                            "provided that the main hardware architecture, system architecture, and cybersecurity "
                            "function design remain unchanged.",
                            "Acceptable differences may include process parameters, equipment appearance, or the "
                            "locations of emergency stop devices or maintenance openings. Such differences must not "
                            "affect the internal industrial computer, system parameter settings, network architecture, "
                            "cybersecurity functions, or default security configuration.",
                        ),
                        "source": "SEMI E187 Semiconductor Equipment Cybersecurity Certification Operations Management Rules, §1.4.5",
                    },
                ],
            },
            {
                "title": "Certification Schedule",
                "items": [
                    {
                        "question": "How can certification accommodate equipment delivery schedules and customization needs (Free Demo)?",
                        "answer": answer_list(
                            "Model-based certification: once an equipment model has been certified, subsequent units "
                            "of the same model do not need to be individually retested. The equipment vendor ensures "
                            "consistency through internal quality and configuration management.",
                            "Flexible testing arrangements: coordinate with the laboratory to test subsequent units "
                            "of the same model or demo units at the factory, or conduct testing in stages aligned with "
                            "equipment assembly and testing schedules, reducing the impact on delivery and production.",
                            "Managing customization differences: adjustments for different process requirements or "
                            "installation environments may be handled under the equipment-series provisions if they "
                            "do not affect cybersecurity-related architecture, functions, or security configuration.",
                        ),
                        "source": "",
                    }
                ],
            },
        ],
    },
}

# Additional category supplied by the user after the initial FAQ set.
FAQ_CONTENT["zh-hant"]["categories"].append(
    {
        "title": "制度參與",
        "items": [
            {
                "question": "如何成為驗證機構",
                "answer": (
                    "<p>須具備 ISO/IEC 17065 認證資格，並通過管理委員會對半導體資安技術能力、"
                    "人員公正性與稽核審查能力之嚴格評估。</p>"
                ),
                "source": "",
            },
            {
                "question": "如何成為實驗室",
                "answer": (
                    "<p>需通過 ISO/IEC 17025 認證，具備符合 SEMI E187 四大構面檢測設備與專職測試人員，"
                    "並完成比對試驗與能力認可。</p>"
                ),
                "source": "",
            },
        ],
    }
)
FAQ_CONTENT["en"]["categories"].append(
    {
        "title": "Scheme Participation",
        "items": [
            {
                "question": "How to Become a Certification Body",
                "answer": (
                    "<p>Must hold ISO/IEC 17065 accreditation and pass the Management Committee's rigorous assessment "
                    "of semiconductor cybersecurity technical competence, personnel impartiality, "
                    "and audit and review capabilities.</p>"
                ),
                "source": "",
            },
            {
                "question": "How to Become a Laboratory",
                "answer": (
                    "<p>Must hold ISO/IEC 17025 accreditation, have testing equipment and dedicated test personnel "
                    "covering the four areas of SEMI E187, and complete comparison testing and competence recognition.</p>"
                ),
                "source": "",
            },
        ],
    }
)
