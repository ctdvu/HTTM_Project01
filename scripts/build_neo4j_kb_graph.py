# -*- coding: utf-8 -*-
"""
Xây dựng Neo4j Knowledge Base tổng hợp từ TẤT CẢ 17 tài liệu y khoa đã duyệt (KB-01 đến KB-17):
- KB-01..KB-09, KB-16: Phác đồ Bộ Y tế Việt Nam (QĐ 5481, 1353, 3087, 1530, 2558, 6064, Viện Dinh dưỡng, SMBG, BMI Châu Á)
- KB-10..KB-15: Hướng dẫn WHO & CDC Hoa Kỳ (WHO Classification, WHO PEN, HEARTS-D, CDC Plate Method, SMBG, Healthy Diet)
- KB-17: Bài viết "Tổng quan về bệnh đái tháo đường" - BS.CKII Nguyễn Xuân Thắng (Bệnh viện Đa khoa Quốc tế Vinmec)
  URL: https://www.vinmec.com/vie/bai-viet/tong-quan-ve-benh-dai-thao-duong-vi

Xuất ra các file:
- kb_graph (Cypher script chuẩn Neo4j)
- kb_graph.cypher (Cypher script chuẩn Neo4j kèm truy vấn mẫu)
- kb_graph.json (Cấu trúc đồ thị Nodes & Relationships dạng JSON)
- data/kb/kb_graph.cypher & data/kb/kb_graph.json
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "data" / "kb" / "documents"
VINMEC_URL = "https://www.vinmec.com/vie/bai-viet/tong-quan-ve-benh-dai-thao-duong-vi"


def build_graph_data() -> dict:
    nodes: list[dict] = []
    relationships: list[dict] = []

    # 1. Các Tổ chức & Tác giả phát hành (Organizations & Authors)
    orgs_and_authors = [
        {
            "id": "ORG_BYT",
            "labels": ["Organization", "MinistryOfHealth"],
            "properties": {
                "id": "ORG_BYT",
                "name": "Bộ Y tế Việt Nam",
                "country": "Việt Nam",
                "role": "Cơ quan ban hành phác đồ chẩn đoán, điều trị và dự phòng đái tháo đường quốc gia",
            },
        },
        {
            "id": "ORG_VINMEC",
            "labels": ["Organization", "Hospital"],
            "properties": {
                "id": "ORG_VINMEC",
                "name": "Bệnh viện Đa khoa Quốc tế Vinmec",
                "service_package": "Gói sàng lọc đái tháo đường, rối loạn mỡ máu",
                "url": "https://www.vinmec.com/vie/",
            },
        },
        {
            "id": "AUTHOR_NGUYEN_XUAN_THANG",
            "labels": ["Author", "Physician"],
            "properties": {
                "id": "AUTHOR_NGUYEN_XUAN_THANG",
                "name": "BS.CKII Nguyễn Xuân Thắng",
                "degree": "Bác sĩ chuyên khoa II",
                "role": "Phó khoa Khám bệnh & Nội khoa kiêm Trưởng Đơn nguyên Nội trú Nội",
                "affiliation": "Bệnh viện Đa khoa Quốc tế Vinmec Central Park",
                "profile_url": "https://www.vinmec.com/vie/chuyen-gia-y-te/nguyen-xuan-thang-51199-vi/",
            },
        },
        {
            "id": "ORG_WHO",
            "labels": ["Organization", "HealthOrganization"],
            "properties": {
                "id": "ORG_WHO",
                "name": "Tổ chức Y tế Thế giới (WHO)",
                "role": "Ban hành phân loại ĐTĐ 2019, gói WHO PEN, HEARTS-D, chuẩn BMI Châu Á và hướng dẫn OGTT",
            },
        },
        {
            "id": "ORG_CDC",
            "labels": ["Organization", "HealthOrganization"],
            "properties": {
                "id": "ORG_CDC",
                "name": "Trung tâm Kiểm soát và Phòng ngừa Dịch bệnh Hoa Kỳ (CDC)",
                "role": "Hướng dẫn thực hành Đĩa ăn Plate Method, đếm Carbohydrate và theo dõi đường huyết tại nhà",
            },
        },
        {
            "id": "ORG_ADA",
            "labels": ["Organization", "MedicalAssociation"],
            "properties": {
                "id": "ORG_ADA",
                "name": "Hiệp hội Đái tháo đường Hoa Kỳ (ADA)",
                "role": "Ban hành 4 tiêu chuẩn chẩn đoán đái tháo đường và tiêu chuẩn tiền đái tháo đường",
            },
        },
    ]
    nodes.extend(orgs_and_authors)
    relationships.append(
        {"source": "AUTHOR_NGUYEN_XUAN_THANG", "target": "ORG_VINMEC", "type": "AFFILIATED_WITH", "properties": {}}
    )

    # 2. Đọc tự động tất cả 17 tài liệu đã duyệt (KB-01 .. KB-17) và các Section của từng tài liệu
    doc_publisher_map = {
        "KB-01": "ORG_BYT",
        "KB-02": "ORG_BYT",
        "KB-03": "ORG_BYT",
        "KB-04": "ORG_BYT",
        "KB-05": "ORG_BYT",
        "KB-06": "ORG_BYT",
        "KB-07": "ORG_BYT",
        "KB-08": "ORG_WHO",
        "KB-09": "ORG_CDC",
        "KB-10": "ORG_WHO",
        "KB-11": "ORG_WHO",
        "KB-12": "ORG_WHO",
        "KB-13": "ORG_CDC",
        "KB-14": "ORG_CDC",
        "KB-15": "ORG_WHO",
        "KB-16": "ORG_WHO",
        "KB-17": "ORG_VINMEC",
    }

    if DOCS_DIR.exists():
        for doc_file in sorted(DOCS_DIR.glob("KB-*.json")):
            doc = json.loads(doc_file.read_text(encoding="utf-8"))
            if doc.get("review_status") != "approved":
                continue
            doc_id = doc["doc_id"]
            node_doc_id = f"DOC_{doc_id.replace('-', '_')}"
            nodes.append({
                "id": node_doc_id,
                "labels": ["KnowledgeSource", "Document"],
                "properties": {
                    "id": node_doc_id,
                    "doc_id": doc_id,
                    "name": f"[{doc_id}] {doc['title']}",
                    "title": doc["title"],
                    "language": doc["language"],
                    "topic": doc["topic"],
                    "url": doc.get("url", ""),
                    "page_count": len(doc.get("pages", [])),
                    "review_status": doc["review_status"],
                    "license_status": doc["license_status"],
                },
            })
            pub_org = doc_publisher_map.get(doc_id)
            if pub_org:
                relationships.append({
                    "source": node_doc_id,
                    "target": pub_org,
                    "type": "PUBLISHED_BY",
                    "properties": {},
                })
            if doc_id == "KB-17":
                relationships.append({
                    "source": node_doc_id,
                    "target": "AUTHOR_NGUYEN_XUAN_THANG",
                    "type": "WRITTEN_BY",
                    "properties": {},
                })

            for idx, page_obj in enumerate(doc.get("pages", []), 1):
                sec_id = f"{node_doc_id}_S{idx}"
                nodes.append({
                    "id": sec_id,
                    "labels": ["DocumentSection"],
                    "properties": {
                        "id": sec_id,
                        "doc_id": doc_id,
                        "page": page_obj.get("page", idx),
                        "name": f"{doc_id} - {page_obj.get('section', f'Phần {idx}')}",
                        "section": page_obj.get("section", ""),
                        "text_excerpt": page_obj.get("text", "")[:320] + ("..." if len(page_obj.get("text", "")) > 320 else ""),
                    },
                })
                relationships.append({
                    "source": node_doc_id,
                    "target": sec_id,
                    "type": "HAS_SECTION",
                    "properties": {"page": page_obj.get("page", idx)},
                })

    # 3. Thực thể Bệnh lý, Phân loại & Tình trạng cấp cứu (Diseases, Subtypes, Acute Conditions)
    clinical_nodes = [
        {
            "id": "DISEASE_DAI_THAO_DUONG",
            "labels": ["Disease", "MetabolicDisease"],
            "properties": {
                "id": "DISEASE_DAI_THAO_DUONG",
                "name": "Bệnh đái tháo đường",
                "aliases": ["Tiểu đường", "Đái tháo đường", "Diabetes Mellitus", "ĐTĐ"],
                "definition": (
                    "Bệnh rối loạn chuyển hóa không đồng nhất, có đặc điểm tăng glucose huyết mạn tính "
                    "do khiếm khuyết về tiết insulin, về tác động của insulin hoặc cả hai."
                ),
                "affected_metabolism": ["Carbohydrate", "Protide", "Lipide"],
                "global_blindness_share": "2.6% tổng số ca mù lòa toàn cầu",
                "amputation_risk_multiplier": 25,
                "cvd_stroke_risk_multiplier": "2 - 3 lần",
                "source_docs": ["KB-01", "KB-10", "KB-12", "KB-17"],
            },
        },
        {
            "id": "CONDITION_TIEN_DTD",
            "labels": ["Condition", "PreDisease"],
            "properties": {
                "id": "CONDITION_TIEN_DTD",
                "name": "Tiền đái tháo đường",
                "aliases": ["Prediabetes", "Tiền tiểu đường"],
                "description": (
                    "Tình trạng rối loạn chuyển hóa glucose cao hơn bình thường nhưng chưa đủ tiêu chuẩn "
                    "chẩn đoán đái tháo đường (bao gồm IFG 100-125 mg/dL, IGT 140-199 mg/dL hoặc HbA1c 5.7% - 6.4%)."
                ),
                "source_docs": ["KB-03", "KB-17"],
            },
        },
        {
            "id": "TYPE_DTD_TYPE_1",
            "labels": ["DiseaseType"],
            "properties": {
                "id": "TYPE_DTD_TYPE_1",
                "name": "Đái tháo đường type 1 (Típ 1)",
                "aliases": ["Tiểu đường type 1", "Type 1 Diabetes"],
                "mechanism": "Phá hủy tế bào beta tụy, dẫn đến thiếu insulin tuyệt đối",
                "distinctive_feature": "Giảm cân ngay cả khi đang ăn nhiều hơn",
                "source_docs": ["KB-01", "KB-10", "KB-17"],
            },
        },
        {
            "id": "TYPE_DTD_TYPE_2",
            "labels": ["DiseaseType"],
            "properties": {
                "id": "TYPE_DTD_TYPE_2",
                "name": "Đái tháo đường type 2 (Típ 2)",
                "aliases": ["Tiểu đường type 2", "Type 2 Diabetes"],
                "mechanism": "Giảm chức năng tế bào beta tụy tiến triển trên nền tảng đề kháng insulin (chiếm đa số ca bệnh)",
                "distinctive_feature": (
                    "Triệu chứng có thể nhẹ không nhận biết được; thường kèm ngứa ran, đau hoặc tê ở tay/chân"
                ),
                "source_docs": ["KB-01", "KB-02", "KB-10", "KB-11", "KB-12", "KB-17"],
            },
        },
        {
            "id": "TYPE_DTD_THAI_KY",
            "labels": ["DiseaseType"],
            "properties": {
                "id": "TYPE_DTD_THAI_KY",
                "name": "Đái tháo đường thai kỳ",
                "aliases": ["Tiểu đường thai kỳ", "Gestational Diabetes Mellitus (GDM)"],
                "mechanism": (
                    "Chẩn đoán trong 3 tháng giữa hoặc 3 tháng cuối của thai kỳ (tầm soát ở tuần 24 - 28) "
                    "và không có bằng chứng về ĐTĐ type 1, type 2 trước đó"
                ),
                "source_docs": ["KB-01", "KB-06", "KB-17"],
            },
        },
        {
            "id": "TYPE_DTD_NGUYEN_NHAN_KHAC",
            "labels": ["DiseaseType"],
            "properties": {
                "id": "TYPE_DTD_NGUYEN_NHAN_KHAC",
                "name": "Đái tháo đường do các nguyên nhân đặc hiệu khác",
                "mechanism": (
                    "Đái tháo đường sơ sinh hoặc do sử dụng thuốc và hóa chất "
                    "(sử dụng glucocorticoid, điều trị HIV/AIDS, hoặc sau cấy ghép mô)"
                ),
                "secondary_causes": [
                    "Đái tháo đường sơ sinh",
                    "Sử dụng glucocorticoid",
                    "Điều trị HIV/AIDS",
                    "Sau cấy ghép mô",
                ],
                "source_docs": ["KB-01", "KB-17"],
            },
        },
        {
            "id": "COND_HA_DUONG_HUYET",
            "labels": ["Condition", "AcuteEmergency"],
            "properties": {
                "id": "COND_HA_DUONG_HUYET",
                "name": "Hạ glucose huyết (Hạ đường huyết)",
                "levels": [
                    "Mức độ 1 (cảnh báo): < 70 mg/dL (3.9 mmol/L) và >= 54 mg/dL (3.0 mmol/L)",
                    "Mức độ 2 (có ý nghĩa lâm sàng): < 54 mg/dL (3.0 mmol/L)",
                    "Mức độ 3 (nặng): Rối loạn ý thức hoặc thể chất nặng cần người khác hỗ trợ cấp cứu 115",
                ],
                "source_docs": ["KB-01", "KB-11"],
            },
        },
        {
            "id": "COND_CAP_CUU_DKA_HHS",
            "labels": ["Condition", "AcuteEmergency"],
            "properties": {
                "id": "COND_CAP_CUU_DKA_HHS",
                "name": "Cấp cứu tăng đường huyết cấp tính (DKA và HHS)",
                "description": (
                    "Nhiễm toan ceton (DKA) và Tăng áp lực thẩm thấu do tăng đường huyết (HHS): "
                    "đường huyết > 250 - 300 mg/dL (> 13.9 - 16.7 mmol/L) kèm nôn ói, đau bụng, thở Kussmaul, hơi thở mùi ceton, lú lẫn, hôn mê"
                ),
                "source_docs": ["KB-01", "KB-11"],
            },
        },

        # 4. Cơ chế sinh lý bệnh (Pathophysiology)
        {
            "id": "PATHO_KHIEM_KHUYET_TIET_INSULIN",
            "labels": ["Pathophysiology"],
            "properties": {
                "id": "PATHO_KHIEM_KHUYET_TIET_INSULIN",
                "name": "Khiếm khuyết tiết insulin",
                "description": "Tế bào beta tuyến tụy bị phá hủy hoặc suy giảm chức năng làm giảm/mất tiết insulin",
                "source_docs": ["KB-01", "KB-10", "KB-17"],
            },
        },
        {
            "id": "PATHO_DE_KHANG_INSULIN",
            "labels": ["Pathophysiology"],
            "properties": {
                "id": "PATHO_DE_KHANG_INSULIN",
                "name": "Khiếm khuyết tác động của insulin (Đề kháng insulin)",
                "description": "Mô cơ thể giảm nhạy cảm với insulin, biểu hiện lâm sàng qua béo phì, dấu gai đen",
                "source_docs": ["KB-01", "KB-10", "KB-17"],
            },
        },
        {
            "id": "PATHO_TANG_GLUCOSE_MAN_TINH",
            "labels": ["Pathophysiology"],
            "properties": {
                "id": "PATHO_TANG_GLUCOSE_MAN_TINH",
                "name": "Tăng glucose huyết mạn tính",
                "description": "Tăng glucose máu kéo dài gây rối loạn chuyển hóa carbohydrate, protide, lipide và tổn thương đa cơ quan",
                "source_docs": ["KB-01", "KB-10", "KB-17"],
            },
        },

        # 5. Các cơ quan đích (Organs)
        {"id": "ORGAN_TIM_MACH", "labels": ["Organ", "BodySystem"], "properties": {"id": "ORGAN_TIM_MACH", "name": "Tim và hệ mạch máu"}},
        {"id": "ORGAN_THAN", "labels": ["Organ"], "properties": {"id": "ORGAN_THAN", "name": "Thận (Cầu thận)"}},
        {"id": "ORGAN_MAT", "labels": ["Organ"], "properties": {"id": "ORGAN_MAT", "name": "Mắt (Đáy mắt & Võng mạc)"}},
        {"id": "ORGAN_THAN_KINH", "labels": ["Organ", "BodySystem"], "properties": {"id": "ORGAN_THAN_KINH", "name": "Hệ thần kinh"}},
        {"id": "ORGAN_RANG", "labels": ["Organ"], "properties": {"id": "ORGAN_RANG", "name": "Răng và mô nha chu"}},
        {"id": "ORGAN_CHI_BAN_CHAN", "labels": ["Organ", "BodyPart"], "properties": {"id": "ORGAN_CHI_BAN_CHAN", "name": "Chi dưới và bàn chân"}},

        # 6. Tiêu chuẩn chẩn đoán, Ngưỡng quy đổi & Mục tiêu điều trị (Diagnostic Criteria & Clinical Rules)
        {
            "id": "DIAG_DTD_FPG",
            "labels": ["DiagnosticCriterion"],
            "properties": {
                "id": "DIAG_DTD_FPG",
                "code": "ADA_BYT_CRITERION_A",
                "name": "Glucose huyết tương lúc đói (FPG) chẩn đoán ĐTĐ",
                "test_type": "Fasting Plasma Glucose (FPG)",
                "threshold_mg_dl": ">= 126 mg/dL",
                "threshold_mmol_l": ">= 7.0 mmol/L",
                "preparation": "Nhịn ăn ít nhất 8 giờ (qua đêm 8 - 14 giờ; chỉ uống nước lọc/nước đun sôi để nguội)",
                "vietnam_practice": "Định lượng glucose huyết tương lúc đói 2 lần >= 126 mg/dL (7.0 mmol/L)",
                "repeat_rule": "Lặp lại lần 2 sau 1 - 7 ngày nếu không có triệu chứng kinh điển",
                "source_docs": ["KB-01", "KB-12", "KB-17"],
            },
        },
        {
            "id": "DIAG_DTD_OGTT",
            "labels": ["DiagnosticCriterion"],
            "properties": {
                "id": "DIAG_DTD_OGTT",
                "code": "ADA_BYT_CRITERION_B",
                "name": "Nghiệm pháp dung nạp glucose đường uống 2 giờ (75g OGTT) chẩn đoán ĐTĐ",
                "test_type": "2-hour 75g Oral Glucose Tolerance Test (OGTT)",
                "threshold_mg_dl": ">= 200 mg/dL",
                "threshold_mmol_l": ">= 11.1 mmol/L",
                "preparation": (
                    "Theo hướng dẫn WHO: Nhịn đói từ nửa đêm, uống 75g glucose hòa tan trong 250-300 ml nước "
                    "trong 5 phút; 3 ngày trước ăn khẩu phần 150-200g carbohydrate/ngày"
                ),
                "repeat_rule": "Lặp lại lần 2 sau 1 - 7 ngày nếu không có triệu chứng kinh điển",
                "source_docs": ["KB-01", "KB-12", "KB-17"],
            },
        },
        {
            "id": "DIAG_DTD_HBA1C",
            "labels": ["DiagnosticCriterion"],
            "properties": {
                "id": "DIAG_DTD_HBA1C",
                "code": "ADA_BYT_CRITERION_C",
                "name": "HbA1c chẩn đoán ĐTĐ",
                "test_type": "HbA1c",
                "threshold_percent": ">= 6.5%",
                "threshold_mmol_mol": ">= 48 mmol/mol",
                "requirement": "Thực hiện tại phòng xét nghiệm được chuẩn hóa quốc tế (NGSP); phản ánh đường huyết 2 - 3 tháng (đời sống hồng cầu ~120 ngày)",
                "source_docs": ["KB-01", "KB-09", "KB-12", "KB-17"],
            },
        },
        {
            "id": "DIAG_DTD_RANDOM_GLUCOSE",
            "labels": ["DiagnosticCriterion"],
            "properties": {
                "id": "DIAG_DTD_RANDOM_GLUCOSE",
                "code": "ADA_BYT_CRITERION_D",
                "name": "Glucose huyết tương bất kỳ kèm triệu chứng kinh điển",
                "test_type": "Random Plasma Glucose",
                "threshold_mg_dl": ">= 200 mg/dL",
                "threshold_mmol_l": ">= 11.1 mmol/L",
                "condition": "Kèm triệu chứng kinh điển của tăng glucose huyết (tiểu nhiều, uống nhiều, ăn nhiều, sụt cân không rõ nguyên nhân)",
                "source_docs": ["KB-01", "KB-17"],
            },
        },
        {
            "id": "DIAG_PRE_IFG",
            "labels": ["DiagnosticCriterion", "PrediabetesCriterion"],
            "properties": {
                "id": "DIAG_PRE_IFG",
                "code": "IFG",
                "name": "Rối loạn glucose huyết đói (IFG)",
                "english_name": "Impaired Fasting Glucose",
                "test_type": "Fasting Plasma Glucose (FPG)",
                "range_mg_dl": "100 - 125 mg/dL",
                "range_mmol_l": "5.6 - 6.9 mmol/L",
                "source_docs": ["KB-03", "KB-17"],
            },
        },
        {
            "id": "DIAG_PRE_IGT",
            "labels": ["DiagnosticCriterion", "PrediabetesCriterion"],
            "properties": {
                "id": "DIAG_PRE_IGT",
                "code": "IGT",
                "name": "Rối loạn dung nạp glucose (IGT)",
                "english_name": "Impaired Glucose Tolerance",
                "test_type": "2-hour 75g OGTT",
                "range_mg_dl": "140 - 199 mg/dL",
                "range_mmol_l": "7.8 - 11.0 mmol/L",
                "source_docs": ["KB-03", "KB-17"],
            },
        },
        {
            "id": "DIAG_PRE_HBA1C",
            "labels": ["DiagnosticCriterion", "PrediabetesCriterion"],
            "properties": {
                "id": "DIAG_PRE_HBA1C",
                "code": "PRE_HBA1C",
                "name": "HbA1c ngưỡng tiền đái tháo đường",
                "test_type": "HbA1c",
                "range_percent": "5.7% - 6.4%",
                "range_mmol_mol": "39 - 47 mmol/mol",
                "source_docs": ["KB-03", "KB-17"],
            },
        },
        {
            "id": "DIAG_GDM_OGTT_24_28W",
            "labels": ["DiagnosticCriterion", "GestationalCriterion"],
            "properties": {
                "id": "DIAG_GDM_OGTT_24_28W",
                "code": "GDM_IADPSG_WHO",
                "name": "Tiêu chuẩn chẩn đoán Đái tháo đường thai kỳ (OGTT 75g ở tuần thai 24 - 28)",
                "fasting_threshold": ">= 92 mg/dL (5.1 mmol/L)",
                "one_hour_threshold": ">= 180 mg/dL (10.0 mmol/L)",
                "two_hour_threshold": ">= 153 mg/dL (8.5 mmol/L)",
                "warning": "Không được áp dụng ngưỡng của người trưởng thành không mang thai để đánh giá cho thai phụ",
                "source_docs": ["KB-06"],
            },
        },
        {
            "id": "RULE_UNIT_CONVERSION",
            "labels": ["ClinicalRule"],
            "properties": {
                "id": "RULE_UNIT_CONVERSION",
                "name": "Quy tắc chuyển đổi đơn vị Glucose huyết tương (mmol/L <-> mg/dL)",
                "formula": "1 mmol/L = 18 mg/dL",
                "safety_rule": "Hệ thống không bao giờ tự đoán đơn vị thiếu vì 7.0 mmol/L là 126 mg/dL nhưng 7.0 mg/dL là hạ đường huyết tử vong",
                "source_docs": ["KB-12"],
            },
        },
        {
            "id": "TARGET_GLYCEMIC_ADULT",
            "labels": ["ClinicalTarget"],
            "properties": {
                "id": "TARGET_GLYCEMIC_ADULT",
                "name": "Mục tiêu kiểm soát đường huyết và chuyển hóa ở người trưởng thành không mang thai",
                "hba1c_target": "< 7.0% (cá thể hóa theo tuổi và bệnh đồng mắc)",
                "preprandial_glucose": "80 - 130 mg/dL (4.4 - 7.2 mmol/L)",
                "postprandial_glucose": "< 180 mg/dL (< 10.0 mmol/L) sau ăn 1 - 2 giờ",
                "bp_target": "< 140/90 mmHg (hoặc < 130/80 mmHg nếu có bệnh thận/nguy cơ tim mạch cao)",
                "source_docs": ["KB-01", "KB-02", "KB-14"],
            },
        },
        {
            "id": "BMI_ASIAN_CLASSIFICATION",
            "labels": ["ClinicalRule", "Anthropometry"],
            "properties": {
                "id": "BMI_ASIAN_CLASSIFICATION",
                "name": "Phân loại Chỉ số Khối cơ thể (BMI) cho người Châu Á - Thái Bình Dương",
                "formula": "BMI = Cân nặng (kg) / [Chiều cao (m)]^2",
                "categories": [
                    "Thiếu cân: BMI < 18.5 kg/m2",
                    "Bình thường: 18.5 <= BMI < 23.0 kg/m2",
                    "Thừa cân: 23.0 <= BMI < 25.0 kg/m2",
                    "Béo phì độ I: 25.0 <= BMI < 30.0 kg/m2",
                    "Béo phì độ II: BMI >= 30.0 kg/m2",
                ],
                "source_docs": ["KB-16", "KB-03", "KB-17"],
            },
        },

        # 7. Triệu chứng (Symptoms)
        {
            "id": "SYM_TIEU_NHIEU",
            "labels": ["Symptom"],
            "properties": {"id": "SYM_TIEU_NHIEU", "name": "Đi tiểu thường xuyên (Tiểu nhiều)", "is_classic_hyperglycemia_symptom": True, "source_docs": ["KB-01", "KB-17"]},
        },
        {
            "id": "SYM_KHAT_NHIEU",
            "labels": ["Symptom"],
            "properties": {"id": "SYM_KHAT_NHIEU", "name": "Cảm thấy rất khát (Uống nhiều)", "is_classic_hyperglycemia_symptom": True, "source_docs": ["KB-01", "KB-17"]},
        },
        {
            "id": "SYM_DOI_NHIEU",
            "labels": ["Symptom"],
            "properties": {"id": "SYM_DOI_NHIEU", "name": "Cảm thấy rất đói ngay cả khi đang ăn (Ăn nhiều)", "is_classic_hyperglycemia_symptom": True, "source_docs": ["KB-01", "KB-17"]},
        },
        {
            "id": "SYM_GIAM_CAN",
            "labels": ["Symptom"],
            "properties": {
                "id": "SYM_GIAM_CAN",
                "name": "Giảm cân không rõ nguyên nhân / Giảm cân ngay cả khi ăn nhiều hơn",
                "is_classic_hyperglycemia_symptom": True,
                "associated_subtype": "Đái tháo đường type 1",
                "source_docs": ["KB-01", "KB-17"],
            },
        },
        {
            "id": "SYM_MET_MOI",
            "labels": ["Symptom"],
            "properties": {"id": "SYM_MET_MOI", "name": "Mệt mỏi nhiều", "is_classic_hyperglycemia_symptom": False, "source_docs": ["KB-17"]},
        },
        {
            "id": "SYM_NHIN_MO",
            "labels": ["Symptom"],
            "properties": {"id": "SYM_NHIN_MO", "name": "Nhìn mờ", "is_classic_hyperglycemia_symptom": False, "source_docs": ["KB-01", "KB-05", "KB-17"]},
        },
        {
            "id": "SYM_CHAM_LANH_VET_THUONG",
            "labels": ["Symptom"],
            "properties": {"id": "SYM_CHAM_LANH_VET_THUONG", "name": "Chậm lành các vết thương hoặc vết loét", "is_classic_hyperglycemia_symptom": False, "source_docs": ["KB-04", "KB-17"]},
        },
        {
            "id": "SYM_TE_BI_TAY_CHAN",
            "labels": ["Symptom"],
            "properties": {
                "id": "SYM_TE_BI_TAY_CHAN",
                "name": "Ngứa ran, đau, hoặc tê ở tay hoặc chân",
                "is_classic_hyperglycemia_symptom": False,
                "associated_subtype": "Đái tháo đường type 2",
                "source_docs": ["KB-04", "KB-17"],
            },
        },

        # 8. Biến chứng mạn tính (Complications)
        {
            "id": "COMP_TIM_MACH",
            "labels": ["Complication"],
            "properties": {
                "id": "COMP_TIM_MACH",
                "name": "Biến chứng tim mạch do đái tháo đường (ASCVD, Nhồi máu cơ tim, Đột quỵ, Suy tim)",
                "manifestations": ["Bệnh động mạch vành", "Nhồi máu cơ tim", "Đột quỵ", "Suy tim"],
                "severity": "Nguyên nhân phổ biến nhất gây tử vong ở người đái tháo đường (tăng nguy cơ 2 - 3 lần)",
                "aggravating_factors": ["Huyết áp cao", "Cholesterol cao", "Glucose máu cao"],
                "source_docs": ["KB-01", "KB-02", "KB-14", "KB-17"],
            },
        },
        {
            "id": "COMP_THAN",
            "labels": ["Complication"],
            "properties": {
                "id": "COMP_THAN",
                "name": "Biến chứng thận do đái tháo đường (Bệnh thận đái tháo đường / CKD)",
                "mechanism": "Tổn thương các mạch máu nhỏ ở cầu thận làm giảm mức lọc cầu thận (eGFR) và suy thận",
                "manifestations": ["Bệnh thận mạn (CKD)", "Suy giảm chức năng thận", "Suy thận giai đoạn cuối"],
                "severity": "Một trong những nguyên nhân hàng đầu gây suy thận",
                "source_docs": ["KB-01", "KB-02", "KB-14", "KB-17"],
            },
        },
        {
            "id": "COMP_THAN_KINH",
            "labels": ["Complication"],
            "properties": {
                "id": "COMP_THAN_KINH",
                "name": "Biến chứng thần kinh & Loét bàn chân đái tháo đường",
                "mechanism": "Tổn thương hệ thần kinh ngoại biên và tự chủ khi glucose máu và huyết áp quá cao",
                "manifestations": [
                    "Bệnh lý thần kinh ngoại biên (đau, ngứa ran, mất cảm giác ở bàn chân/chi)",
                    "Loét bàn chân và nhiễm trùng nghiêm trọng dẫn đến cắt cụt chi dưới",
                    "Rối loạn tiêu hóa và rối loạn cương dương",
                ],
                "severity": "Nguy cơ cắt cụt chi cao gấp 25 lần so với người không mắc đái tháo đường",
                "source_docs": ["KB-01", "KB-04", "KB-14", "KB-17"],
            },
        },
        {
            "id": "COMP_MAT_VONG_MAC",
            "labels": ["Complication"],
            "properties": {
                "id": "COMP_MAT_VONG_MAC",
                "name": "Biến chứng mắt (Bệnh võng mạc đái tháo đường)",
                "mechanism": "Tổn thương tích tụ lâu dài của các mạch máu nhỏ trong võng mạc do đường huyết, huyết áp và cholesterol cao",
                "manifestations": ["Bệnh võng mạc tiểu đường", "Giảm thị lực", "Mù lòa"],
                "severity": "Chiếm khoảng 2.6% tổng số ca mù lòa trên toàn cầu",
                "source_docs": ["KB-01", "KB-05", "KB-14", "KB-17"],
            },
        },
        {
            "id": "COMP_NHIEM_KHUAN_RANG",
            "labels": ["Complication"],
            "properties": {
                "id": "COMP_NHIEM_KHUAN_RANG",
                "name": "Nhiễm khuẩn và bệnh lý răng miệng",
                "manifestations": ["Tăng nguy cơ mắc các bệnh nhiễm khuẩn", "Tổn thương răng và mô nha chu"],
                "severity": "Làm nặng thêm tình trạng kiểm soát đường huyết",
                "source_docs": ["KB-17"],
            },
        },

        # 9. Nhóm đối tượng tầm soát & Yếu tố nguy cơ (Screening Groups & Risk Factors)
        {
            "id": "SCREEN_OVERWEIGHT_ADULT",
            "labels": ["ScreeningGroup"],
            "properties": {
                "id": "SCREEN_OVERWEIGHT_ADULT",
                "name": "Người lớn thừa cân/béo phì có yếu tố nguy cơ (QĐ 3087/QĐ-BYT & Vinmec)",
                "bmi_criterion": "BMI >= 23 kg/m2 (hoặc cân nặng > 120% cân nặng lý tưởng)",
                "condition": "Kèm theo ít nhất 1 trong 10 yếu tố nguy cơ đái tháo đường",
                "source_docs": ["KB-03", "KB-16", "KB-17"],
            },
        },
        {
            "id": "SCREEN_AGE_45_PLUS",
            "labels": ["ScreeningGroup"],
            "properties": {
                "id": "SCREEN_AGE_45_PLUS",
                "name": "Người từ 45 tuổi trở lên",
                "age_criterion": ">= 45 tuổi",
                "condition": "Thực hiện xét nghiệm phát hiện sớm đái tháo đường ngay cả khi không có dấu hiệu/triệu chứng",
                "source_docs": ["KB-17"],
            },
        },
        {
            "id": "SCREEN_QD3087_SCORE",
            "labels": ["ScreeningGroup", "ClinicalTool"],
            "properties": {
                "id": "SCREEN_QD3087_SCORE",
                "name": "Bảng điểm đánh giá nguy cơ đái tháo đường típ 2 (Quyết định 3087/QĐ-BYT)",
                "bmi_criterion": "Chấm điểm theo Tuổi (0-3đ), Giới tính (0-1đ), ĐTĐ thai kỳ (0-1đ), Gia đình (0-1đ), Tăng HA (0-1đ), Vận động (0-1đ), BMI châu Á (0-3đ)",
                "condition": "Tổng điểm >= 5 điểm: Nguy cơ cao mắc tiền ĐTĐ hoặc ĐTĐ típ 2, khuyến nghị xét nghiệm máu",
                "source_docs": ["KB-03"],
            },
        },
        {
            "id": "RF_IT_VAN_DONG",
            "labels": ["RiskFactor"],
            "properties": {"id": "RF_IT_VAN_DONG", "name": "Ít vận động thể lực (< 150 phút/tuần)", "category": "Lối sống", "source_docs": ["KB-03", "KB-08", "KB-17"]},
        },
        {
            "id": "RF_TIEN_SU_GIA_DINH",
            "labels": ["RiskFactor"],
            "properties": {
                "id": "RF_TIEN_SU_GIA_DINH",
                "name": "Gia đình có người bị đái tháo đường thế hệ cận kề",
                "detail": "Bố, mẹ, anh chị em ruột mắc đái tháo đường",
                "category": "Di truyền / Gia đình",
                "source_docs": ["KB-03", "KB-17"],
            },
        },
        {
            "id": "RF_TANG_HUYET_AP",
            "labels": ["RiskFactor"],
            "properties": {
                "id": "RF_TANG_HUYET_AP",
                "name": "Tăng huyết áp",
                "threshold": "Huyết áp tâm thu >= 140 mmHg và/hoặc tâm trương >= 90 mmHg hoặc đang dùng thuốc hạ huyết áp",
                "category": "Bệnh lý đồng mắc",
                "source_docs": ["KB-03", "KB-17"],
            },
        },
        {
            "id": "RF_ROI_LOAN_LIPID",
            "labels": ["RiskFactor"],
            "properties": {
                "id": "RF_ROI_LOAN_LIPID",
                "name": "Rối loạn lipid máu (HDL thấp / Triglyceride cao)",
                "threshold": "HDL cholesterol < 35 mg/dL (0.9 mmol/L) và/hoặc Triglyceride > 250 mg/dL (2.82 mmol/L)",
                "category": "Chuyển hóa",
                "source_docs": ["KB-17"],
            },
        },
        {
            "id": "RF_VONG_BUNG_TO",
            "labels": ["RiskFactor"],
            "properties": {
                "id": "RF_VONG_BUNG_TO",
                "name": "Vùng bụng to (Béo bụng)",
                "threshold": "Nam >= 90 cm, Nữ >= 80 cm",
                "category": "Nhân trắc học",
                "source_docs": ["KB-17"],
            },
        },
        {
            "id": "RF_BUONG_TRUNG_DA_NANG",
            "labels": ["RiskFactor"],
            "properties": {
                "id": "RF_BUONG_TRUNG_DA_NANG",
                "name": "Phụ nữ bị hội chứng buồng trứng đa nang (PCOS)",
                "category": "Nội tiết / Sản phụ khoa",
                "source_docs": ["KB-17"],
            },
        },
        {
            "id": "RF_TIEN_SU_DTD_THAI_KY",
            "labels": ["RiskFactor"],
            "properties": {
                "id": "RF_TIEN_SU_DTD_THAI_KY",
                "name": "Phụ nữ có tiền sử mắc đái tháo đường thai kỳ",
                "category": "Tiền sử sản khoa",
                "source_docs": ["KB-03", "KB-06", "KB-17"],
            },
        },
        {
            "id": "RF_TIEN_SU_TIEN_DTD",
            "labels": ["RiskFactor"],
            "properties": {
                "id": "RF_TIEN_SU_TIEN_DTD",
                "name": "Tiền sử HbA1c >= 5.7% (39 mmol/mol), rối loạn glucose huyết đói (IFG) hoặc rối loạn dung nạp glucose (IGT)",
                "threshold": "HbA1c >= 5.7%, IFG hoặc IGT ở lần xét nghiệm trước",
                "category": "Tiền sử xét nghiệm",
                "source_docs": ["KB-03", "KB-17"],
            },
        },
        {
            "id": "RF_DAU_HIEU_DE_KHANG_INSULIN",
            "labels": ["RiskFactor"],
            "properties": {
                "id": "RF_DAU_HIEU_DE_KHANG_INSULIN",
                "name": "Có dấu hiệu đề kháng insulin trên lâm sàng (béo phì, dấu gai đen)",
                "category": "Lâm sàng",
                "source_docs": ["KB-17"],
            },
        },
        {
            "id": "RF_BENH_TIM_MACH_XO_VUA",
            "labels": ["RiskFactor"],
            "properties": {
                "id": "RF_BENH_TIM_MACH_XO_VUA",
                "name": "Tiền sử có bệnh tim mạch do xơ vữa động mạch (ASCVD)",
                "category": "Tiền sử tim mạch",
                "source_docs": ["KB-02", "KB-17"],
            },
        },

        # 10. Biện pháp Quản lý, Dinh dưỡng, Vận động & Phòng ngừa (Management & Prevention Measures)
        {
            "id": "PREV_KIEM_SOAT_CHI_SO",
            "labels": ["ManagementMeasure", "Prevention"],
            "properties": {
                "id": "PREV_KIEM_SOAT_CHI_SO",
                "name": "Duy trì đường máu (HbA1c < 7%), huyết áp (< 140/90 hoặc < 130/80 mmHg) và cholesterol bình thường",
                "benefit": "Trì hoãn và ngăn ngừa các biến chứng mạch máu lớn (tim mạch, đột quỵ) và mạch máu nhỏ (thận, thần kinh, võng mạc)",
                "source_docs": ["KB-01", "KB-02", "KB-05", "KB-14", "KB-17"],
            },
        },
        {
            "id": "PREV_CHAM_SOC_BAN_CHAN",
            "labels": ["ManagementMeasure", "Prevention"],
            "properties": {
                "id": "PREV_CHAM_SOC_BAN_CHAN",
                "name": "5 bước chăm sóc bàn chân hàng ngày (QĐ 1530/QĐ-BYT) và theo dõi đa chuyên khoa (Vinmec)",
                "steps": [
                    "1. Kiểm tra bàn chân mỗi ngày (kể cả kẽ ngón và lòng bàn chân)",
                    "2. Rửa chân bằng nước ấm (< 37 độ C), lau khô kẽ ngón",
                    "3. Thoa kem dưỡng ẩm vùng da khô nhưng không bôi vào kẽ ngón",
                    "4. Cắt móng chân ngang, không tự dùng vật sắc nhọn cắt chai chân",
                    "5. Mang tất mềm và giày dép vừa vặn, không đi chân trần",
                ],
                "benefit": "Phát hiện sớm tổn thương mất cảm giác, ngăn ngừa loét bàn chân và cắt cụt chi dưới",
                "source_docs": ["KB-04", "KB-11", "KB-17"],
            },
        },
        {
            "id": "PREV_KHAM_MAT_DINH_KY",
            "labels": ["ManagementMeasure", "Prevention"],
            "properties": {
                "id": "PREV_KHAM_MAT_DINH_KY",
                "name": "Khám/chụp đáy mắt tầm soát ngay khi chẩn đoán ĐTĐ típ 2 và định kỳ hàng năm (QĐ 2558/QĐ-BYT)",
                "benefit": "Phát hiện và quản lý sớm bệnh võng mạc đái tháo đường, ngăn ngừa mù lòa",
                "source_docs": ["KB-05", "KB-11", "KB-17"],
            },
        },
        {
            "id": "PREV_DINH_DUONG_PLATE_METHOD",
            "labels": ["ManagementMeasure", "NutritionGuide"],
            "properties": {
                "id": "PREV_DINH_DUONG_PLATE_METHOD",
                "name": "Phương pháp Đĩa ăn (Plate Method 20-23 cm) & Đếm Carbohydrate (Viện Dinh dưỡng & CDC)",
                "rules": [
                    "1/2 đĩa: Rau củ không chứa tinh bột (rau cải, bông cải xanh, dưa chuột, cà chua)",
                    "1/4 đĩa: Đạm nạc (cá, thịt gia cầm bỏ da, đậu phụ, trứng)",
                    "1/4 đĩa: Tinh bột giàu chất xơ / GI thấp (gạo lứt, yến mạch, ngũ cốc nguyên hạt)",
                    "1 đơn vị trao đổi carbohydrate (1 serving) = 15 gam carbohydrate; ăn rau trước cơm giúp giảm đỉnh đường huyết sau ăn",
                ],
                "benefit": "Kiểm soát đường huyết sau ăn, duy trì cân nặng hợp lý",
                "source_docs": ["KB-07", "KB-13", "KB-17"],
            },
        },
        {
            "id": "PREV_DINH_DUONG_GI_WHO",
            "labels": ["ManagementMeasure", "NutritionGuide"],
            "properties": {
                "id": "PREV_DINH_DUONG_GI_WHO",
                "name": "Chọn thực phẩm chỉ số đường huyết thấp (GI <= 55) & Chế độ ăn lành mạnh WHO",
                "rules": [
                    "GI thấp (<= 55): gạo lứt, yến mạch, đậu đỗ, táo, bưởi, rau xanh; hạn chế GI cao (>= 70)",
                    "Giới hạn đường tự do < 10% tổng năng lượng (tối ưu < 5%)",
                    "Giới hạn lượng muối < 5g/ngày (~2g natri) và ăn >= 400g (5 khẩu phần) rau quả mỗi ngày",
                ],
                "benefit": "Dự phòng bệnh không lây nhiễm (NCD) và ổn định đường huyết",
                "source_docs": ["KB-07", "KB-15"],
            },
        },
        {
            "id": "PREV_VAN_DONG_THE_LUC",
            "labels": ["ManagementMeasure", "LifestyleGuide"],
            "properties": {
                "id": "PREV_VAN_DONG_THE_LUC",
                "name": "Vận động thể lực >= 150 phút/tuần & Giảm 5% - 7% cân nặng (QĐ 3087/QĐ-BYT & WHO)",
                "rules": [
                    "Tập aerobic cường độ trung bình >= 150 phút/tuần (chia >= 3 ngày/tuần, không nghỉ quá 2 ngày liên tiếp)",
                    "Kết hợp tập kháng lực 2 - 3 buổi/tuần ở các ngày không liên tiếp",
                    "Mỗi 30 phút ngồi tĩnh tại nên đứng dậy đi lại nhẹ nhàng 2 - 3 phút",
                    "Giảm 5% - 7% cân nặng ban đầu nếu thừa cân/béo phì (BMI >= 23 kg/m2)",
                ],
                "benefit": "Tăng độ nhạy insulin của mô cơ, giảm HbA1c và ngăn tiến triển từ tiền ĐTĐ sang ĐTĐ típ 2",
                "source_docs": ["KB-03", "KB-08"],
            },
        },
        {
            "id": "PREV_THEO_DOI_SMBG_HBA1C",
            "labels": ["ManagementMeasure", "MonitoringGuide"],
            "properties": {
                "id": "PREV_THEO_DOI_SMBG_HBA1C",
                "name": "Tự theo dõi đường huyết mao mạch tại nhà (SMBG) kết hợp xét nghiệm HbA1c định kỳ",
                "benefit": "Đánh giá đáp ứng với bữa ăn, vận động và phát hiện sớm hạ/tăng đường huyết cấp tính",
                "source_docs": ["KB-09", "KB-14"],
            },
        },
        {
            "id": "PREV_XU_TRI_HA_DUONG_HUYET_15_15",
            "labels": ["ManagementMeasure", "EmergencyProtocol"],
            "properties": {
                "id": "PREV_XU_TRI_HA_DUONG_HUYET_15_15",
                "name": "Quy tắc 15-15 xử trí hạ đường huyết & Cấp cứu 115 (QĐ 5481/QĐ-BYT)",
                "benefit": (
                    "Khi người bệnh còn tỉnh và nuốt được: dùng 15g carbohydrate hấp thu nhanh và đo lại sau 15 phút. "
                    "Khi lơ mơ, co giật hoặc bất tỉnh: tuyệt đối không đổ đồ ăn/uống vào miệng và gọi cấp cứu 115 ngay"
                ),
                "source_docs": ["KB-01", "KB-11"],
            },
        },
    ]
    nodes.extend(clinical_nodes)

    # 11. Các mối quan hệ y khoa cốt lõi (Core Clinical Relationships)
    core_rels = [
        # Subtypes & Precursor
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "TYPE_DTD_TYPE_1", "type": "HAS_SUBTYPE", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "TYPE_DTD_TYPE_2", "type": "HAS_SUBTYPE", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "TYPE_DTD_THAI_KY", "type": "HAS_SUBTYPE", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "TYPE_DTD_NGUYEN_NHAN_KHAC", "type": "HAS_SUBTYPE", "properties": {}},
        {"source": "CONDITION_TIEN_DTD", "target": "DISEASE_DAI_THAO_DUONG", "type": "PRECURSOR_OF", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "COND_HA_DUONG_HUYET", "type": "HAS_ACUTE_EMERGENCY", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "COND_CAP_CUU_DKA_HHS", "type": "HAS_ACUTE_EMERGENCY", "properties": {}},

        # Pathophysiology
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "PATHO_KHIEM_KHUYET_TIET_INSULIN", "type": "CAUSED_BY_MECHANISM", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "PATHO_DE_KHANG_INSULIN", "type": "CAUSED_BY_MECHANISM", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "PATHO_TANG_GLUCOSE_MAN_TINH", "type": "CHARACTERIZED_BY", "properties": {}},
        {"source": "TYPE_DTD_TYPE_1", "target": "PATHO_KHIEM_KHUYET_TIET_INSULIN", "type": "CAUSED_BY_MECHANISM", "properties": {"detail": "Phá hủy tế bào beta tụy gây thiếu insulin tuyệt đối"}},
        {"source": "TYPE_DTD_TYPE_2", "target": "PATHO_DE_KHANG_INSULIN", "type": "CAUSED_BY_MECHANISM", "properties": {"detail": "Giảm chức năng tế bào beta tụy trên nền tảng đề kháng insulin"}},
        {"source": "TYPE_DTD_TYPE_2", "target": "PATHO_KHIEM_KHUYET_TIET_INSULIN", "type": "CAUSED_BY_MECHANISM", "properties": {"detail": "Giảm chức năng tế bào beta tụy tiến triển"}},

        # Affected Organs
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "ORGAN_TIM_MACH", "type": "AFFECTS_ORGAN", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "ORGAN_THAN", "type": "AFFECTS_ORGAN", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "ORGAN_MAT", "type": "AFFECTS_ORGAN", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "ORGAN_THAN_KINH", "type": "AFFECTS_ORGAN", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "ORGAN_RANG", "type": "AFFECTS_ORGAN", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "ORGAN_CHI_BAN_CHAN", "type": "AFFECTS_ORGAN", "properties": {}},

        # Diagnostic Criteria & Targets
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "DIAG_DTD_FPG", "type": "DIAGNOSED_BY", "properties": {"standard": "ADA / Bộ Y tế / WHO"}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "DIAG_DTD_OGTT", "type": "DIAGNOSED_BY", "properties": {"standard": "ADA / Bộ Y tế / WHO"}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "DIAG_DTD_HBA1C", "type": "DIAGNOSED_BY", "properties": {"standard": "ADA / Bộ Y tế / WHO"}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "DIAG_DTD_RANDOM_GLUCOSE", "type": "DIAGNOSED_BY", "properties": {"standard": "ADA / Bộ Y tế"}},
        {"source": "TYPE_DTD_THAI_KY", "target": "DIAG_GDM_OGTT_24_28W", "type": "DIAGNOSED_BY", "properties": {"standard": "QĐ 6064/QĐ-BYT & IADPSG/WHO"}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "TARGET_GLYCEMIC_ADULT", "type": "HAS_TREATMENT_TARGET", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "RULE_UNIT_CONVERSION", "type": "GOVERNED_BY_RULE", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "BMI_ASIAN_CLASSIFICATION", "type": "GOVERNED_BY_RULE", "properties": {}},

        {"source": "DIAG_DTD_FPG", "target": "ORG_ADA", "type": "STANDARDIZED_BY", "properties": {}},
        {"source": "DIAG_DTD_OGTT", "target": "ORG_ADA", "type": "STANDARDIZED_BY", "properties": {}},
        {"source": "DIAG_DTD_OGTT", "target": "ORG_WHO", "type": "PROTOCOL_BY", "properties": {}},
        {"source": "DIAG_DTD_HBA1C", "target": "ORG_ADA", "type": "STANDARDIZED_BY", "properties": {}},
        {"source": "DIAG_DTD_RANDOM_GLUCOSE", "target": "ORG_ADA", "type": "STANDARDIZED_BY", "properties": {}},

        {"source": "CONDITION_TIEN_DTD", "target": "DIAG_PRE_IFG", "type": "DIAGNOSED_BY", "properties": {}},
        {"source": "CONDITION_TIEN_DTD", "target": "DIAG_PRE_IGT", "type": "DIAGNOSED_BY", "properties": {}},
        {"source": "CONDITION_TIEN_DTD", "target": "DIAG_PRE_HBA1C", "type": "DIAGNOSED_BY", "properties": {}},

        # Symptoms
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "SYM_TIEU_NHIEU", "type": "HAS_SYMPTOM", "properties": {"type": "Triệu chứng kinh điển"}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "SYM_KHAT_NHIEU", "type": "HAS_SYMPTOM", "properties": {"type": "Triệu chứng kinh điển"}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "SYM_DOI_NHIEU", "type": "HAS_SYMPTOM", "properties": {"type": "Triệu chứng kinh điển"}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "SYM_GIAM_CAN", "type": "HAS_SYMPTOM", "properties": {"type": "Triệu chứng kinh điển"}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "SYM_MET_MOI", "type": "HAS_SYMPTOM", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "SYM_NHIN_MO", "type": "HAS_SYMPTOM", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "SYM_CHAM_LANH_VET_THUONG", "type": "HAS_SYMPTOM", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "SYM_TE_BI_TAY_CHAN", "type": "HAS_SYMPTOM", "properties": {}},
        {"source": "TYPE_DTD_TYPE_1", "target": "SYM_GIAM_CAN", "type": "CHARACTERISTIC_SYMPTOM", "properties": {}},
        {"source": "TYPE_DTD_TYPE_2", "target": "SYM_TE_BI_TAY_CHAN", "type": "CHARACTERISTIC_SYMPTOM", "properties": {}},

        # Complications & Organ Damage
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "COMP_TIM_MACH", "type": "CAUSES_COMPLICATION", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "COMP_THAN", "type": "CAUSES_COMPLICATION", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "COMP_THAN_KINH", "type": "CAUSES_COMPLICATION", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "COMP_MAT_VONG_MAC", "type": "CAUSES_COMPLICATION", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "COMP_NHIEM_KHUAN_RANG", "type": "CAUSES_COMPLICATION", "properties": {}},

        {"source": "COMP_TIM_MACH", "target": "ORGAN_TIM_MACH", "type": "DAMAGES_ORGAN", "properties": {}},
        {"source": "COMP_THAN", "target": "ORGAN_THAN", "type": "DAMAGES_ORGAN", "properties": {}},
        {"source": "COMP_THAN_KINH", "target": "ORGAN_THAN_KINH", "type": "DAMAGES_ORGAN", "properties": {}},
        {"source": "COMP_THAN_KINH", "target": "ORGAN_CHI_BAN_CHAN", "type": "DAMAGES_ORGAN", "properties": {}},
        {"source": "COMP_MAT_VONG_MAC", "target": "ORGAN_MAT", "type": "DAMAGES_ORGAN", "properties": {}},
        {"source": "COMP_NHIEM_KHUAN_RANG", "target": "ORGAN_RANG", "type": "DAMAGES_ORGAN", "properties": {}},

        # Screening & Risk Factors
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "SCREEN_OVERWEIGHT_ADULT", "type": "REQUIRES_SCREENING_FOR", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "SCREEN_AGE_45_PLUS", "type": "REQUIRES_SCREENING_FOR", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "SCREEN_QD3087_SCORE", "type": "REQUIRES_SCREENING_FOR", "properties": {}},

        {"source": "SCREEN_OVERWEIGHT_ADULT", "target": "RF_IT_VAN_DONG", "type": "INCLUDES_RISK_FACTOR", "properties": {}},
        {"source": "SCREEN_OVERWEIGHT_ADULT", "target": "RF_TIEN_SU_GIA_DINH", "type": "INCLUDES_RISK_FACTOR", "properties": {}},
        {"source": "SCREEN_OVERWEIGHT_ADULT", "target": "RF_TANG_HUYET_AP", "type": "INCLUDES_RISK_FACTOR", "properties": {}},
        {"source": "SCREEN_OVERWEIGHT_ADULT", "target": "RF_ROI_LOAN_LIPID", "type": "INCLUDES_RISK_FACTOR", "properties": {}},
        {"source": "SCREEN_OVERWEIGHT_ADULT", "target": "RF_VONG_BUNG_TO", "type": "INCLUDES_RISK_FACTOR", "properties": {}},
        {"source": "SCREEN_OVERWEIGHT_ADULT", "target": "RF_BUONG_TRUNG_DA_NANG", "type": "INCLUDES_RISK_FACTOR", "properties": {}},
        {"source": "SCREEN_OVERWEIGHT_ADULT", "target": "RF_TIEN_SU_DTD_THAI_KY", "type": "INCLUDES_RISK_FACTOR", "properties": {}},
        {"source": "SCREEN_OVERWEIGHT_ADULT", "target": "RF_TIEN_SU_TIEN_DTD", "type": "INCLUDES_RISK_FACTOR", "properties": {}},
        {"source": "SCREEN_OVERWEIGHT_ADULT", "target": "RF_DAU_HIEU_DE_KHANG_INSULIN", "type": "INCLUDES_RISK_FACTOR", "properties": {}},
        {"source": "SCREEN_OVERWEIGHT_ADULT", "target": "RF_BENH_TIM_MACH_XO_VUA", "type": "INCLUDES_RISK_FACTOR", "properties": {}},

        {"source": "DISEASE_DAI_THAO_DUONG", "target": "RF_IT_VAN_DONG", "type": "HAS_RISK_FACTOR", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "RF_TIEN_SU_GIA_DINH", "type": "HAS_RISK_FACTOR", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "RF_TANG_HUYET_AP", "type": "HAS_RISK_FACTOR", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "RF_ROI_LOAN_LIPID", "type": "HAS_RISK_FACTOR", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "RF_VONG_BUNG_TO", "type": "HAS_RISK_FACTOR", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "RF_BUONG_TRUNG_DA_NANG", "type": "HAS_RISK_FACTOR", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "RF_TIEN_SU_DTD_THAI_KY", "type": "HAS_RISK_FACTOR", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "RF_TIEN_SU_TIEN_DTD", "type": "HAS_RISK_FACTOR", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "RF_DAU_HIEU_DE_KHANG_INSULIN", "type": "HAS_RISK_FACTOR", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "RF_BENH_TIM_MACH_XO_VUA", "type": "HAS_RISK_FACTOR", "properties": {}},

        # Management & Prevention
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "PREV_KIEM_SOAT_CHI_SO", "type": "MANAGED_BY", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "PREV_CHAM_SOC_BAN_CHAN", "type": "MANAGED_BY", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "PREV_KHAM_MAT_DINH_KY", "type": "MANAGED_BY", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "PREV_DINH_DUONG_PLATE_METHOD", "type": "MANAGED_BY", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "PREV_DINH_DUONG_GI_WHO", "type": "MANAGED_BY", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "PREV_VAN_DONG_THE_LUC", "type": "MANAGED_BY", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "PREV_THEO_DOI_SMBG_HBA1C", "type": "MANAGED_BY", "properties": {}},
        {"source": "DISEASE_DAI_THAO_DUONG", "target": "PREV_XU_TRI_HA_DUONG_HUYET_15_15", "type": "MANAGED_BY", "properties": {}},
        {"source": "CONDITION_TIEN_DTD", "target": "PREV_VAN_DONG_THE_LUC", "type": "MANAGED_BY", "properties": {}},
        {"source": "CONDITION_TIEN_DTD", "target": "PREV_DINH_DUONG_PLATE_METHOD", "type": "MANAGED_BY", "properties": {}},
        {"source": "COND_HA_DUONG_HUYET", "target": "PREV_XU_TRI_HA_DUONG_HUYET_15_15", "type": "MANAGED_BY", "properties": {}},

        {"source": "PREV_KIEM_SOAT_CHI_SO", "target": "COMP_TIM_MACH", "type": "PREVENTS_COMPLICATION", "properties": {}},
        {"source": "PREV_KIEM_SOAT_CHI_SO", "target": "COMP_THAN", "type": "PREVENTS_COMPLICATION", "properties": {}},
        {"source": "PREV_KIEM_SOAT_CHI_SO", "target": "COMP_THAN_KINH", "type": "PREVENTS_COMPLICATION", "properties": {}},
        {"source": "PREV_KIEM_SOAT_CHI_SO", "target": "COMP_MAT_VONG_MAC", "type": "PREVENTS_COMPLICATION", "properties": {}},
        {"source": "PREV_CHAM_SOC_BAN_CHAN", "target": "COMP_THAN_KINH", "type": "PREVENTS_COMPLICATION", "properties": {}},
        {"source": "PREV_KHAM_MAT_DINH_KY", "target": "COMP_MAT_VONG_MAC", "type": "PREVENTS_COMPLICATION", "properties": {}},
    ]
    relationships.extend(core_rels)

    # 12. Liên kết truy vết từng thực thể y khoa về các tài liệu gốc (EVIDENCED_IN -> DOC_KB_XX)
    existing_node_ids = {n["id"] for n in nodes}
    for node in clinical_nodes:
        for doc_code in node["properties"].get("source_docs", []):
            target_doc_node = f"DOC_{doc_code.replace('-', '_')}"
            if target_doc_node in existing_node_ids:
                relationships.append({
                    "source": node["id"],
                    "target": target_doc_node,
                    "type": "EVIDENCED_IN",
                    "properties": {"doc_id": doc_code},
                })

    return {
        "metadata": {
            "kb_name": "GlucoSense Multi-Source Diabetes Neo4j Knowledge Graph (KB-01..KB-17)",
            "source_url": VINMEC_URL,
            "approved_documents_included": 17,
            "document_ids": [f"KB-{i:02d}" for i in range(1, 18)],
            "created_at": datetime.now().isoformat(),
            "node_count": len(nodes),
            "relationship_count": len(relationships),
        },
        "nodes": nodes,
        "relationships": relationships,
    }


def _cypher_val(val) -> str:
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, (int, float)):
        return str(val)
    if isinstance(val, list):
        items = ", ".join(_cypher_val(x) for x in val)
        return f"[{items}]"
    escaped = str(val).replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def generate_cypher_script(graph_data: dict) -> str:
    lines = [
        "// =============================================================================",
        "// NEO4J KNOWLEDGE BASE TỔNG HỢP TỪ TẤT CẢ 17 TÀI LIỆU (KB-01 ĐẾN KB-17)",
        "// Bao gồm: Bộ Y tế Việt Nam, WHO, CDC Hoa Kỳ, ADA và Bệnh viện ĐKQT Vinmec",
        f"// Bài viết Vinmec (KB-17): {VINMEC_URL}",
        f"// Tổng số Nodes: {len(graph_data['nodes'])} | Tổng số Relationships: {len(graph_data['relationships'])}",
        "// =============================================================================",
        "",
        "// 1. TẠO RÀNG BUỘC DUY NHẤT (CONSTRAINTS)",
        "CREATE CONSTRAINT entity_id_unique IF NOT EXISTS FOR (n:Entity) REQUIRE n.id IS UNIQUE;",
        "CREATE CONSTRAINT doc_id_unique IF NOT EXISTS FOR (n:KnowledgeSource) REQUIRE n.id IS UNIQUE;",
        "CREATE CONSTRAINT disease_id_unique IF NOT EXISTS FOR (n:Disease) REQUIRE n.id IS UNIQUE;",
        "CREATE CONSTRAINT criterion_id_unique IF NOT EXISTS FOR (n:DiagnosticCriterion) REQUIRE n.id IS UNIQUE;",
        "CREATE CONSTRAINT symptom_id_unique IF NOT EXISTS FOR (n:Symptom) REQUIRE n.id IS UNIQUE;",
        "CREATE CONSTRAINT complication_id_unique IF NOT EXISTS FOR (n:Complication) REQUIRE n.id IS UNIQUE;",
        "CREATE CONSTRAINT risk_factor_id_unique IF NOT EXISTS FOR (n:RiskFactor) REQUIRE n.id IS UNIQUE;",
        "",
        "// 2. KHỞI TẠO CÁC NÚT (NODES)",
    ]

    for node in graph_data["nodes"]:
        labels_str = ":".join(["Entity"] + node["labels"])
        props = node["properties"]
        props_pairs = [f"{k}: {_cypher_val(v)}" for k, v in props.items() if k != "id"]
        set_clause = ",\n    ".join([f"n.{pair.split(': ', 1)[0]} = {pair.split(': ', 1)[1]}" for pair in props_pairs])
        lines.append(f'MERGE (n:{labels_str} {{id: {_cypher_val(node["id"])}}})')
        if set_clause:
            lines.append(f"SET {set_clause};")
        else:
            lines.append(";")
        lines.append("")

    lines.append("// 3. KHỞI TẠO CÁC QUAN HỆ (RELATIONSHIPS)")
    for rel in graph_data["relationships"]:
        src = _cypher_val(rel["source"])
        tgt = _cypher_val(rel["target"])
        rtype = rel["type"]
        rprops = rel.get("properties", {})
        if rprops:
            prop_str = " {" + ", ".join(f"{k}: {_cypher_val(v)}" for k, v in rprops.items()) + "}"
        else:
            prop_str = ""
        lines.append(
            f"MATCH (a:Entity {{id: {src}}}), (b:Entity {{id: {tgt}}}) "
            f"MERGE (a)-[:{rtype}{prop_str}]->(b);"
        )

    lines.extend([
        "",
        "// =============================================================================",
        "// 4. CÁC CÂU TRUY VẤN CYPHER MẪU ĐỂ XEM KNOWLEDGE BASE TRÊN NEO4J",
        "// =============================================================================",
        "",
        "// [Query 1] Xem toàn bộ đồ thị tri thức (Nodes & Relationships):",
        "// MATCH (n)-[r]->(m) RETURN n, r, m LIMIT 250;",
        "",
        "// [Query 2] Xem tất cả 17 tài liệu nguồn (KB-01..KB-17) và các thực thể được chứng thực:",
        "// MATCH p = (e:Entity)-[:EVIDENCED_IN]->(doc:KnowledgeSource)-[:PUBLISHED_BY]->(org:Organization) RETURN p;",
        "",
        "// [Query 3] Xem nhánh bài viết Vinmec (KB-17), tác giả BS.CKII Nguyễn Xuân Thắng và các tri thức liên kết:",
        "// MATCH p = (e)-[:EVIDENCED_IN]->(doc:KnowledgeSource {doc_id: 'KB-17'})-[:WRITTEN_BY|PUBLISHED_BY]->(who) RETURN p;",
        "",
        "// [Query 4] Xem sơ đồ Chẩn đoán Đái tháo đường, Tiền đái tháo đường và Đái tháo đường thai kỳ:",
        "// MATCH p = (d)-[:DIAGNOSED_BY|HAS_SUBTYPE|PRECURSOR_OF]->(c) RETURN p;",
        "",
        "// [Query 5] Xem sơ đồ Biến chứng -> Cơ quan tổn thương <- Biện pháp phòng ngừa:",
        "// MATCH p1 = (d:Disease {id: 'DISEASE_DAI_THAO_DUONG'})-[:CAUSES_COMPLICATION]->(comp:Complication)-[:DAMAGES_ORGAN]->(org:Organ)",
        "// OPTIONAL MATCH p2 = (prev:ManagementMeasure)-[:PREVENTS_COMPLICATION]->(comp)",
        "// RETURN p1, p2;",
        "",
    ])
    return "\n".join(lines)


def main():
    graph_data = build_graph_data()
    cypher_script = generate_cypher_script(graph_data)

    kb_graph_raw_path = ROOT / "kb_graph"
    kb_graph_cypher_path = ROOT / "kb_graph.cypher"
    kb_graph_json_path = ROOT / "kb_graph.json"
    data_kb_cypher_path = ROOT / "data" / "kb" / "kb_graph.cypher"
    data_kb_json_path = ROOT / "data" / "kb" / "kb_graph.json"

    kb_graph_raw_path.write_text(cypher_script, encoding="utf-8")
    kb_graph_cypher_path.write_text(cypher_script, encoding="utf-8")
    kb_graph_json_path.write_text(json.dumps(graph_data, ensure_ascii=False, indent=2), encoding="utf-8")

    data_kb_cypher_path.parent.mkdir(parents=True, exist_ok=True)
    data_kb_cypher_path.write_text(cypher_script, encoding="utf-8")
    data_kb_json_path.write_text(json.dumps(graph_data, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Created: {kb_graph_raw_path}")
    print(f"Created: {kb_graph_cypher_path}")
    print(f"Created: {kb_graph_json_path}")
    print(f"Approved Docs Included: {graph_data['metadata']['approved_documents_included']}")
    print(f"Nodes: {graph_data['metadata']['node_count']} | Relationships: {graph_data['metadata']['relationship_count']}")


if __name__ == "__main__":
    main()
