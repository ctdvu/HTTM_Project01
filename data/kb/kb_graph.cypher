// =============================================================================
// NEO4J KNOWLEDGE BASE TỔNG HỢP TỪ TẤT CẢ 17 TÀI LIỆU (KB-01 ĐẾN KB-17)
// Bao gồm: Bộ Y tế Việt Nam, WHO, CDC Hoa Kỳ, ADA và Bệnh viện ĐKQT Vinmec
// Bài viết Vinmec (KB-17): https://www.vinmec.com/vie/bai-viet/tong-quan-ve-benh-dai-thao-duong-vi
// Tổng số Nodes: 112 | Tổng số Relationships: 279
// =============================================================================

// 1. TẠO RÀNG BUỘC DUY NHẤT (CONSTRAINTS)
CREATE CONSTRAINT entity_id_unique IF NOT EXISTS FOR (n:Entity) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT doc_id_unique IF NOT EXISTS FOR (n:KnowledgeSource) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT disease_id_unique IF NOT EXISTS FOR (n:Disease) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT criterion_id_unique IF NOT EXISTS FOR (n:DiagnosticCriterion) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT symptom_id_unique IF NOT EXISTS FOR (n:Symptom) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT complication_id_unique IF NOT EXISTS FOR (n:Complication) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT risk_factor_id_unique IF NOT EXISTS FOR (n:RiskFactor) REQUIRE n.id IS UNIQUE;

// 2. KHỞI TẠO CÁC NÚT (NODES)
MERGE (n:Entity:Organization:MinistryOfHealth {id: "ORG_BYT"})
SET n.name = "Bộ Y tế Việt Nam",
    n.country = "Việt Nam",
    n.role = "Cơ quan ban hành phác đồ chẩn đoán, điều trị và dự phòng đái tháo đường quốc gia";

MERGE (n:Entity:Organization:Hospital {id: "ORG_VINMEC"})
SET n.name = "Bệnh viện Đa khoa Quốc tế Vinmec",
    n.service_package = "Gói sàng lọc đái tháo đường, rối loạn mỡ máu",
    n.url = "https://www.vinmec.com/vie/";

MERGE (n:Entity:Author:Physician {id: "AUTHOR_NGUYEN_XUAN_THANG"})
SET n.name = "BS.CKII Nguyễn Xuân Thắng",
    n.degree = "Bác sĩ chuyên khoa II",
    n.role = "Phó khoa Khám bệnh & Nội khoa kiêm Trưởng Đơn nguyên Nội trú Nội",
    n.affiliation = "Bệnh viện Đa khoa Quốc tế Vinmec Central Park",
    n.profile_url = "https://www.vinmec.com/vie/chuyen-gia-y-te/nguyen-xuan-thang-51199-vi/";

MERGE (n:Entity:Organization:HealthOrganization {id: "ORG_WHO"})
SET n.name = "Tổ chức Y tế Thế giới (WHO)",
    n.role = "Ban hành phân loại ĐTĐ 2019, gói WHO PEN, HEARTS-D, chuẩn BMI Châu Á và hướng dẫn OGTT";

MERGE (n:Entity:Organization:HealthOrganization {id: "ORG_CDC"})
SET n.name = "Trung tâm Kiểm soát và Phòng ngừa Dịch bệnh Hoa Kỳ (CDC)",
    n.role = "Hướng dẫn thực hành Đĩa ăn Plate Method, đếm Carbohydrate và theo dõi đường huyết tại nhà";

MERGE (n:Entity:Organization:MedicalAssociation {id: "ORG_ADA"})
SET n.name = "Hiệp hội Đái tháo đường Hoa Kỳ (ADA)",
    n.role = "Ban hành 4 tiêu chuẩn chẩn đoán đái tháo đường và tiêu chuẩn tiền đái tháo đường";

MERGE (n:Entity:KnowledgeSource:Document {id: "DOC_KB_01"})
SET n.doc_id = "KB-01",
    n.name = "[KB-01] Quyết định 5481/QĐ-BYT - Hướng dẫn chẩn đoán và điều trị đái tháo đường típ 2",
    n.title = "Quyết định 5481/QĐ-BYT - Hướng dẫn chẩn đoán và điều trị đái tháo đường típ 2",
    n.language = "vi",
    n.topic = "diagnosis_management",
    n.url = "https://kcb.vn/phac-do/huong-dan-chan-doan-va-dieu-tri-dai-thao-duong-tip-2.html",
    n.page_count = 5,
    n.review_status = "approved",
    n.license_status = "approved";

MERGE (n:Entity:DocumentSection {id: "DOC_KB_01_S1"})
SET n.doc_id = "KB-01",
    n.page = 5,
    n.name = "KB-01 - 1. Định nghĩa và Phân loại Đái tháo đường",
    n.section = "1. Định nghĩa và Phân loại Đái tháo đường",
    n.text_excerpt = "Đái tháo đường (ĐTĐ) là bệnh rối loạn chuyển hóa không đồng nhất, có đặc điểm tăng glucose huyết mạn tính do khiếm khuyết về tiết insulin, về tác dụng của insulin, hoặc cả hai. Tăng glucose mạn tính trong thời gian dài gây nên những rối loạn chuyển hóa carbohydrate, protide, lipide, gây tổn thương ở nhiều cơ quan khác ...";

MERGE (n:Entity:DocumentSection {id: "DOC_KB_01_S2"})
SET n.doc_id = "KB-01",
    n.page = 8,
    n.name = "KB-01 - 2. Tiêu chuẩn chẩn đoán đái tháo đường (Quyết định 5481/QĐ-BYT)",
    n.section = "2. Tiêu chuẩn chẩn đoán đái tháo đường (Quyết định 5481/QĐ-BYT)",
    n.text_excerpt = "Tiêu chuẩn chẩn đoán đái tháo đường dựa vào 1 trong 4 tiêu chuẩn sau đây:
a) Glucose huyết tương lúc đói (fasting plasma glucose - FPG) >= 126 mg/dL (hay >= 7,0 mmol/L). Bệnh nhân phải nhịn ăn (không uống nước ngọt, có thể uống nước lọc, nước đun sôi để nguội) ít nhất 8 giờ.
b) Glucose huyết tương ở thời điểm sau 2 giờ...";

MERGE (n:Entity:DocumentSection {id: "DOC_KB_01_S3"})
SET n.doc_id = "KB-01",
    n.page = 19,
    n.name = "KB-01 - 3. Mục tiêu kiểm soát đường huyết và chỉ số chuyển hóa ở người trưởng thành",
    n.section = "3. Mục tiêu kiểm soát đường huyết và chỉ số chuyển hóa ở người trưởng thành",
    n.text_excerpt = "Mục tiêu chung khi điều trị đái tháo đường ở người trưởng thành không có thai (tham khảo theo hướng dẫn Bộ Y tế):
- HbA1c: mục tiêu chung < 7,0% (cần cá thể hóa theo tuổi, thời gian mắc bệnh, bệnh đồng mắc và nguy cơ hạ đường huyết).
- Glucose huyết mao mạch lúc đói, trước ăn: 80 - 130 mg/dL (4,4 - 7,2 mmol/L).
- Đỉnh ...";

MERGE (n:Entity:DocumentSection {id: "DOC_KB_01_S4"})
SET n.doc_id = "KB-01",
    n.page = 42,
    n.name = "KB-01 - 4. Nhận biết và xử trí hạ đường huyết",
    n.section = "4. Nhận biết và xử trí hạ đường huyết",
    n.text_excerpt = "Hạ glucose huyết được phân làm 3 mức độ:
- Mức độ 1 (cảnh báo): Glucose huyết < 70 mg/dL (3,9 mmol/L) và >= 54 mg/dL (3,0 mmol/L).
- Mức độ 2 (hạ đường huyết có ý nghĩa lâm sàng): Glucose huyết < 54 mg/dL (3,0 mmol/L).
- Mức độ 3 (hạ đường huyết nặng): Rối loạn ý thức hoặc thể chất nặng cần người khác hỗ trợ cấp cứu.
T...";

MERGE (n:Entity:DocumentSection {id: "DOC_KB_01_S5"})
SET n.doc_id = "KB-01",
    n.page = 48,
    n.name = "KB-01 - 5. Cấp cứu tăng đường huyết cấp tính (DKA và HHS)",
    n.section = "5. Cấp cứu tăng đường huyết cấp tính (DKA và HHS)",
    n.text_excerpt = "Nhiễm toan ceton do đái tháo đường (DKA) và Tình trạng tăng áp lực thẩm thấu do tăng đường huyết (HHS) là hai biến chứng cấp tính đe dọa tính mạng.
Dấu hiệu cảnh báo cần đưa đi cấp cứu 115 ngay lập tức: đường huyết tăng rất cao (> 250 - 300 mg/dL hoặc > 13,9 - 16,7 mmol/L) kèm theo nôn ói liên tục, đau bụng, thở nhanh ...";

MERGE (n:Entity:KnowledgeSource:Document {id: "DOC_KB_02"})
SET n.doc_id = "KB-02",
    n.name = "[KB-02] Quyết định 1353/QĐ-BYT - Sửa đổi, bổ sung một số điểm của Hướng dẫn 5481/QĐ-BYT",
    n.title = "Quyết định 1353/QĐ-BYT - Sửa đổi, bổ sung một số điểm của Hướng dẫn 5481/QĐ-BYT",
    n.language = "vi",
    n.topic = "diagnosis_management",
    n.url = "https://thuvienphapluat.vn/van-ban/The-thao-Y-te/Quyet-dinh-1353-QD-BYT-2021",
    n.page_count = 1,
    n.review_status = "approved",
    n.license_status = "approved";

MERGE (n:Entity:DocumentSection {id: "DOC_KB_02_S1"})
SET n.doc_id = "KB-02",
    n.page = 2,
    n.name = "KB-02 - Cập nhật đánh giá nguy cơ tim mạch - thận trong đái tháo đường típ 2",
    n.section = "Cập nhật đánh giá nguy cơ tim mạch - thận trong đái tháo đường típ 2",
    n.text_excerpt = "Quyết định 1353/QĐ-BYT bổ sung hướng dẫn đánh giá toàn diện các yếu tố nguy cơ tim mạch do xơ vữa (ASCVD), suy tim và bệnh thận mạn (CKD) ở người bệnh đái tháo đường típ 2. Việc lựa chọn phác đồ điều trị cần được bác sĩ cân nhắc dựa trên bệnh lý tim mạch - thận đi kèm, chức năng lọc cầu thận (eGFR) và nguy cơ hạ đường ...";

MERGE (n:Entity:KnowledgeSource:Document {id: "DOC_KB_03"})
SET n.doc_id = "KB-03",
    n.name = "[KB-03] Quyết định 3087/QĐ-BYT - Hướng dẫn chẩn đoán và điều trị tiền đái tháo đường",
    n.title = "Quyết định 3087/QĐ-BYT - Hướng dẫn chẩn đoán và điều trị tiền đái tháo đường",
    n.language = "vi",
    n.topic = "screening_prediabetes",
    n.url = "https://kcb.vn/phac-do/huong-dan-chan-doan-va-dieu-tri-tien-dai-thao-duong.html",
    n.page_count = 3,
    n.review_status = "approved",
    n.license_status = "approved";

MERGE (n:Entity:DocumentSection {id: "DOC_KB_03_S1"})
SET n.doc_id = "KB-03",
    n.page = 4,
    n.name = "KB-03 - 1. Tiêu chuẩn chẩn đoán tiền đái tháo đường",
    n.section = "1. Tiêu chuẩn chẩn đoán tiền đái tháo đường",
    n.text_excerpt = "Tiền đái tháo đường là tình trạng mức glucose huyết cao hơn bình thường nhưng chưa đạt tiêu chuẩn chẩn đoán đái tháo đường.
Chẩn đoán tiền đái tháo đường khi có một trong các rối loạn sau:
- Rối loạn glucose huyết đói (IFG): Glucose huyết tương lúc đói từ 100 đến 125 mg/dL (5,6 - 6,9 mmol/L).
- Rối loạn dung nạp glucos...";

MERGE (n:Entity:DocumentSection {id: "DOC_KB_03_S2"})
SET n.doc_id = "KB-03",
    n.page = 6,
    n.name = "KB-03 - 2. Bảng điểm đánh giá nguy cơ đái tháo đường típ 2 ở người trưởng thành",
    n.section = "2. Bảng điểm đánh giá nguy cơ đái tháo đường típ 2 ở người trưởng thành",
    n.text_excerpt = "Bảng câu hỏi sàng lọc nguy cơ tiền đái tháo đường và đái tháo đường típ 2 theo Quyết định 3087/QĐ-BYT áp dụng cho người trưởng thành chưa được chẩn đoán ĐTĐ và không mang thai:
- Tuổi: Dưới 40 tuổi (0 điểm); 40 - 49 tuổi (1 điểm); 50 - 59 tuổi (2 điểm); >= 60 tuổi (3 điểm).
- Giới tính: Nam (1 điểm); Nữ (0 điểm).
- Tiề...";

MERGE (n:Entity:DocumentSection {id: "DOC_KB_03_S3"})
SET n.doc_id = "KB-03",
    n.page = 10,
    n.name = "KB-03 - 3. Can thiệp lối sống ở người tiền đái tháo đường",
    n.section = "3. Can thiệp lối sống ở người tiền đái tháo đường",
    n.text_excerpt = "Can thiệp lối sống tích cực là nền tảng điều trị tiền đái tháo đường: giảm 5% - 7% cân nặng ban đầu nếu thừa cân hoặc béo phì (BMI >= 23 kg/m2 ở người châu Á), duy trì hoạt động thể lực mức độ trung bình ít nhất 150 phút mỗi tuần (chia tối thiểu 3 - 5 ngày/tuần, không nghỉ quá 2 ngày liên tiếp), tăng cường chất xơ và r...";

MERGE (n:Entity:KnowledgeSource:Document {id: "DOC_KB_04"})
SET n.doc_id = "KB-04",
    n.name = "[KB-04] Quyết định 1530/QĐ-BYT - Hướng dẫn chẩn đoán và điều trị loét bàn chân do đái tháo đường",
    n.title = "Quyết định 1530/QĐ-BYT - Hướng dẫn chẩn đoán và điều trị loét bàn chân do đái tháo đường",
    n.language = "vi",
    n.topic = "complications_foot",
    n.url = "https://kcb.vn/phac-do/huong-dan-chan-doan-va-dieu-tri-loet-ban-chan-do-dai-thao-duong.html",
    n.page_count = 1,
    n.review_status = "approved",
    n.license_status = "approved";

MERGE (n:Entity:DocumentSection {id: "DOC_KB_04_S1"})
SET n.doc_id = "KB-04",
    n.page = 7,
    n.name = "KB-04 - Chăm sóc bàn chân hàng ngày và phòng ngừa loét bàn chân",
    n.section = "Chăm sóc bàn chân hàng ngày và phòng ngừa loét bàn chân",
    n.text_excerpt = "Hướng dẫn chăm sóc bàn chân dự phòng cho người bệnh đái tháo đường:
1. Kiểm tra bàn chân mỗi ngày (kể cả kẽ ngón chân và lòng bàn chân, có thể dùng gương) để phát hiện sớm vết phồng rộp, vết xước, đổi màu da hoặc sưng nóng.
2. Rửa chân hàng ngày bằng nước ấm (kiểm tra nhiệt độ nước dưới 37 độ C trước khi ngâm rửa, khôn...";

MERGE (n:Entity:KnowledgeSource:Document {id: "DOC_KB_05"})
SET n.doc_id = "KB-05",
    n.name = "[KB-05] Quyết định 2558/QĐ-BYT - Hướng dẫn chẩn đoán, điều trị và quản lý bệnh võng mạc đái tháo đường",
    n.title = "Quyết định 2558/QĐ-BYT - Hướng dẫn chẩn đoán, điều trị và quản lý bệnh võng mạc đái tháo đường",
    n.language = "vi",
    n.topic = "complications_eye",
    n.url = "https://kcb.vn/phac-do/huong-dan-chan-doan-dieu-tri-va-quan-ly-benh-vong-mac-dai-thao-duong.html",
    n.page_count = 1,
    n.review_status = "approved",
    n.license_status = "approved";

MERGE (n:Entity:DocumentSection {id: "DOC_KB_05_S1"})
SET n.doc_id = "KB-05",
    n.page = 6,
    n.name = "KB-05 - Tầm soát định kỳ bệnh võng mạc đái tháo đường",
    n.section = "Tầm soát định kỳ bệnh võng mạc đái tháo đường",
    n.text_excerpt = "Bệnh võng mạc đái tháo đường là nguyên nhân hàng đầu gây giảm thị lực và mù lòa nếu không được phát hiện sớm. Người bệnh đái tháo đường típ 2 cần được khám đáy mắt hoặc chụp ảnh đáy mắt tầm soát ngay tại thời điểm được chẩn đoán, sau đó khám định kỳ hàng năm (hoặc dày hơn theo chỉ định của bác sĩ nhãn khoa). Kiểm soát ...";

MERGE (n:Entity:KnowledgeSource:Document {id: "DOC_KB_06"})
SET n.doc_id = "KB-06",
    n.name = "[KB-06] Quyết định 6064/QĐ-BYT - Hướng dẫn quốc gia dự phòng và kiểm soát đái tháo đường thai kỳ",
    n.title = "Quyết định 6064/QĐ-BYT - Hướng dẫn quốc gia dự phòng và kiểm soát đái tháo đường thai kỳ",
    n.language = "vi",
    n.topic = "gestational_diabetes",
    n.url = "https://kcb.vn/van-ban/quyet-dinh-6064-qd-byt",
    n.page_count = 1,
    n.review_status = "approved",
    n.license_status = "approved";

MERGE (n:Entity:DocumentSection {id: "DOC_KB_06_S1"})
SET n.doc_id = "KB-06",
    n.page = 9,
    n.name = "KB-06 - Tầm soát đái tháo đường thai kỳ ở tuần thai 24 - 28",
    n.section = "Tầm soát đái tháo đường thai kỳ ở tuần thai 24 - 28",
    n.text_excerpt = "Đái tháo đường thai kỳ được tầm soát bằng nghiệm pháp dung nạp 75g glucose đường uống (OGTT) ở tuổi thai 24 - 28 tuần đối với thai phụ chưa từng được chẩn đoán ĐTĐ trước đó.
Ngưỡng chẩn đoán đái tháo đường thai kỳ (theo tiêu chuẩn IADPSG/WHO) khác với ngưỡng người trưởng thành không mang thai:
- Glucose huyết tương lúc...";

MERGE (n:Entity:KnowledgeSource:Document {id: "DOC_KB_07"})
SET n.doc_id = "KB-07",
    n.name = "[KB-07] Hướng dẫn Dinh dưỡng Tiết chế cho Người bệnh Đái tháo đường - Bộ Y tế",
    n.title = "Hướng dẫn Dinh dưỡng Tiết chế cho Người bệnh Đái tháo đường - Bộ Y tế",
    n.language = "vi",
    n.topic = "nutrition",
    n.url = "https://viendinhduong.vn/vi/dinh-duong-lam-sang/dinh-duong-cho-nguoi-benh-dai-thao-duong.html",
    n.page_count = 2,
    n.review_status = "approved",
    n.license_status = "approved";

MERGE (n:Entity:DocumentSection {id: "DOC_KB_07_S1"})
SET n.doc_id = "KB-07",
    n.page = 3,
    n.name = "KB-07 - Nguyên tắc dinh dưỡng và Phương pháp Đĩa ăn (Plate Method)",
    n.section = "Nguyên tắc dinh dưỡng và Phương pháp Đĩa ăn (Plate Method)",
    n.text_excerpt = "Nguyên tắc dinh dưỡng cho người đái tháo đường típ 2 nhằm duy trì glucose huyết gần mức bình thường, đạt cân nặng hợp lý và dự phòng biến chứng:
1. Phương pháp Đĩa ăn (Diabetes Plate Method - đĩa đường kính khoảng 20-23 cm):
- 1/2 đĩa là rau củ không chứa tinh bột (rau cải, bông cải xanh, dưa chuột, cà chua, mướp, bầu....";

MERGE (n:Entity:DocumentSection {id: "DOC_KB_07_S2"})
SET n.doc_id = "KB-07",
    n.page = 5,
    n.name = "KB-07 - Chỉ số đường huyết của thực phẩm (GI) và Tải đường huyết (GL)",
    n.section = "Chỉ số đường huyết của thực phẩm (GI) và Tải đường huyết (GL)",
    n.text_excerpt = "Chỉ số đường huyết của thực phẩm (Glycemic Index - GI) phản ánh tốc độ làm tăng đường huyết sau ăn của thực phẩm chứa tinh bột:
- Thực phẩm GI thấp (GI <= 55): gạo lứt, yến mạch nguyên cám, đậu đỗ, táo, bưởi, rau xanh.
- Thực phẩm GI trung bình (56 - 69): khoai lang luộc, bánh mì đen.
- Thực phẩm GI cao (>= 70): cơm tr...";

MERGE (n:Entity:KnowledgeSource:Document {id: "DOC_KB_08"})
SET n.doc_id = "KB-08",
    n.name = "[KB-08] Hướng dẫn Vận động Thể lực ở Người trưởng thành mắc Đái tháo đường Típ 2",
    n.title = "Hướng dẫn Vận động Thể lực ở Người trưởng thành mắc Đái tháo đường Típ 2",
    n.language = "vi",
    n.topic = "lifestyle_exercise",
    n.url = "https://who.int/publications/i/item/9789240015128",
    n.page_count = 1,
    n.review_status = "approved",
    n.license_status = "approved";

MERGE (n:Entity:DocumentSection {id: "DOC_KB_08_S1"})
SET n.doc_id = "KB-08",
    n.page = 4,
    n.name = "KB-08 - Lợi ích và khuyến nghị vận động thể lực",
    n.section = "Lợi ích và khuyến nghị vận động thể lực",
    n.text_excerpt = "Vận động thể lực thường xuyên giúp tăng độ nhạy insulin của mô cơ, cải thiện kiểm soát glucose huyết và HbA1c, hỗ trợ kiểm soát cân nặng, giảm huyết áp và giảm nguy cơ tim mạch.
Khuyến nghị chung cho người trưởng thành:
- Tập aerobic cường độ trung bình (đi bộ nhanh, đạp xe, bơi lội) ít nhất 150 phút/tuần, chia ít nhất...";

MERGE (n:Entity:KnowledgeSource:Document {id: "DOC_KB_09"})
SET n.doc_id = "KB-09",
    n.name = "[KB-09] Hướng dẫn Tự theo dõi Đường huyết Mao mạch tại nhà (SMBG)",
    n.title = "Hướng dẫn Tự theo dõi Đường huyết Mao mạch tại nhà (SMBG)",
    n.language = "vi",
    n.topic = "monitoring",
    n.url = "https://cdc.gov/diabetes/treatment/monitoring-blood-sugar.html",
    n.page_count = 1,
    n.review_status = "approved",
    n.license_status = "approved";

MERGE (n:Entity:DocumentSection {id: "DOC_KB_09_S1"})
SET n.doc_id = "KB-09",
    n.page = 2,
    n.name = "KB-09 - Ý nghĩa của việc theo dõi glucose máu và HbA1c",
    n.section = "Ý nghĩa của việc theo dõi glucose máu và HbA1c",
    n.text_excerpt = "Theo dõi glucose máu giúp người bệnh và nhân viên y tế biết mức đường huyết đáp ứng ra sao với bữa ăn, vận động và phác đồ điều trị, đồng thời phát hiện kịp thời tình trạng hạ đường huyết hoặc tăng đường huyết quá mức.
Thời điểm đo thường gặp gồm: lúc đói buổi sáng (nhịn ăn ít nhất 8 giờ), trước bữa ăn, sau bữa ăn 1 - ...";

MERGE (n:Entity:KnowledgeSource:Document {id: "DOC_KB_10"})
SET n.doc_id = "KB-10",
    n.name = "[KB-10] WHO Classification of Diabetes Mellitus (2019)",
    n.title = "WHO Classification of Diabetes Mellitus (2019)",
    n.language = "en",
    n.topic = "diagnosis_management",
    n.url = "https://iris.who.int/handle/10665/325182",
    n.page_count = 1,
    n.review_status = "approved",
    n.license_status = "approved";

MERGE (n:Entity:DocumentSection {id: "DOC_KB_10_S1"})
SET n.doc_id = "KB-10",
    n.page = 11,
    n.name = "KB-10 - Classification and Pathophysiology of Diabetes Mellitus",
    n.section = "Classification and Pathophysiology of Diabetes Mellitus",
    n.text_excerpt = "Diabetes mellitus is a group of metabolic disorders characterized by chronic hyperglycaemia resulting from defects in insulin secretion, insulin action, or both. Type 2 diabetes accounts for the vast majority of diabetes cases globally and is characterized by insulin resistance and progressive beta-cell dysfunction. Di...";

MERGE (n:Entity:KnowledgeSource:Document {id: "DOC_KB_11"})
SET n.doc_id = "KB-11",
    n.name = "[KB-11] WHO Package of Essential Noncommunicable (PEN) Disease Interventions for Primary Health Care",
    n.title = "WHO Package of Essential Noncommunicable (PEN) Disease Interventions for Primary Health Care",
    n.language = "en",
    n.topic = "primary_care",
    n.url = "https://www.who.int/publications/i/item/9789240009226",
    n.page_count = 1,
    n.review_status = "approved",
    n.license_status = "approved";

MERGE (n:Entity:DocumentSection {id: "DOC_KB_11_S1"})
SET n.doc_id = "KB-11",
    n.page = 25,
    n.name = "KB-11 - WHO PEN Primary Care Protocol for Type 2 Diabetes",
    n.section = "WHO PEN Primary Care Protocol for Type 2 Diabetes",
    n.text_excerpt = "WHO PEN recommends integrated primary care management for diabetes and hypertension, including cardiovascular risk assessment, counselling on healthy diet, tobacco cessation, regular physical activity, weight control, annual foot and eye examinations, and timely referral for emergency signs such as altered consciousnes...";

MERGE (n:Entity:KnowledgeSource:Document {id: "DOC_KB_12"})
SET n.doc_id = "KB-12",
    n.name = "[KB-12] HEARTS-D: Diagnosis and Management of Type 2 Diabetes (WHO)",
    n.title = "HEARTS-D: Diagnosis and Management of Type 2 Diabetes (WHO)",
    n.language = "en",
    n.topic = "diagnosis_management",
    n.url = "https://www.who.int/publications/i/item/who-ucn-ncd-20.1",
    n.page_count = 1,
    n.review_status = "approved",
    n.license_status = "approved";

MERGE (n:Entity:DocumentSection {id: "DOC_KB_12_S1"})
SET n.doc_id = "KB-12",
    n.page = 14,
    n.name = "KB-12 - Diagnostic Thresholds and Unit Conversion for Plasma Glucose",
    n.section = "Diagnostic Thresholds and Unit Conversion for Plasma Glucose",
    n.text_excerpt = "Diagnostic thresholds for diabetes mellitus in non-pregnant adults are: Fasting plasma glucose >= 7.0 mmol/L (126 mg/dL), 2-hour post-load plasma glucose after 75g oral glucose tolerance test (OGTT) >= 11.1 mmol/L (200 mg/dL), or HbA1c >= 6.5% (48 mmol/mol). To convert glucose between mmol/L and mg/dL: 1 mmol/L equals ...";

MERGE (n:Entity:KnowledgeSource:Document {id: "DOC_KB_13"})
SET n.doc_id = "KB-13",
    n.name = "[KB-13] CDC Diabetes Meal Planning & Carbohydrate Counting Guide",
    n.title = "CDC Diabetes Meal Planning & Carbohydrate Counting Guide",
    n.language = "en",
    n.topic = "nutrition",
    n.url = "https://www.cdc.gov/diabetes/healthy-eating/diabetes-meal-planning.html",
    n.page_count = 1,
    n.review_status = "approved",
    n.license_status = "approved";

MERGE (n:Entity:DocumentSection {id: "DOC_KB_13_S1"})
SET n.doc_id = "KB-13",
    n.page = 1,
    n.name = "KB-13 - Plate Method and Carbohydrate Servings",
    n.section = "Plate Method and Carbohydrate Servings",
    n.text_excerpt = "The Plate Method is a simple visual way to plan balanced diabetes-friendly meals without complex weighing: fill half of a 9-inch plate with non-starchy vegetables, one quarter with lean protein, and one quarter with quality carbohydrate foods. In carbohydrate counting, one standard carbohydrate choice (or serving) equa...";

MERGE (n:Entity:KnowledgeSource:Document {id: "DOC_KB_14"})
SET n.doc_id = "KB-14",
    n.name = "[KB-14] CDC Managing Blood Sugar and Preventing Complications",
    n.title = "CDC Managing Blood Sugar and Preventing Complications",
    n.language = "en",
    n.topic = "monitoring",
    n.url = "https://www.cdc.gov/diabetes/treatment/index.html",
    n.page_count = 1,
    n.review_status = "approved",
    n.license_status = "approved";

MERGE (n:Entity:DocumentSection {id: "DOC_KB_14_S1"})
SET n.doc_id = "KB-14",
    n.page = 2,
    n.name = "KB-14 - Why Monitoring Blood Glucose Matters",
    n.section = "Why Monitoring Blood Glucose Matters",
    n.text_excerpt = "Regular blood glucose monitoring helps track the effects of food, physical activity, stress, and illness on blood sugar levels. Keeping blood glucose, blood pressure, and cholesterol close to target ranges reduces long-term microvascular complications (retinopathy, nephropathy, neuropathy) and macrovascular cardiovascu...";

MERGE (n:Entity:KnowledgeSource:Document {id: "DOC_KB_15"})
SET n.doc_id = "KB-15",
    n.name = "[KB-15] WHO Guideline on Healthy Diet and Physical Activity for NCD Prevention",
    n.title = "WHO Guideline on Healthy Diet and Physical Activity for NCD Prevention",
    n.language = "en",
    n.topic = "lifestyle_exercise",
    n.url = "https://www.who.int/news-room/fact-sheets/detail/healthy-diet",
    n.page_count = 1,
    n.review_status = "approved",
    n.license_status = "approved";

MERGE (n:Entity:DocumentSection {id: "DOC_KB_15_S1"})
SET n.doc_id = "KB-15",
    n.page = 3,
    n.name = "KB-15 - Core Principles of a Healthy Diet",
    n.section = "Core Principles of a Healthy Diet",
    n.text_excerpt = "A healthy diet helps protect against noncommunicable diseases including type 2 diabetes. Core principles include: limiting free sugars to less than 10% of total energy intake (ideally below 5%), replacing saturated and trans fats with unsaturated fats, keeping salt intake below 5 g per day (approximately 2 g sodium), a...";

MERGE (n:Entity:KnowledgeSource:Document {id: "DOC_KB_16"})
SET n.doc_id = "KB-16",
    n.name = "[KB-16] Phân loại Chỉ số Khối cơ thể (BMI) cho Người trưởng thành Châu Á - Thái Bình Dương (WHO WPRO & Bộ Y tế)",
    n.title = "Phân loại Chỉ số Khối cơ thể (BMI) cho Người trưởng thành Châu Á - Thái Bình Dương (WHO WPRO & Bộ Y tế)",
    n.language = "vi",
    n.topic = "anthropometry_bmi",
    n.url = "https://iris.who.int/handle/10665/206936",
    n.page_count = 1,
    n.review_status = "approved",
    n.license_status = "approved";

MERGE (n:Entity:DocumentSection {id: "DOC_KB_16_S1"})
SET n.doc_id = "KB-16",
    n.page = 18,
    n.name = "KB-16 - Công thức BMI và Ngưỡng phân loại cho người Châu Á",
    n.section = "Công thức BMI và Ngưỡng phân loại cho người Châu Á",
    n.text_excerpt = "Chỉ số khối cơ thể (Body Mass Index - BMI) được tính bằng công thức: BMI = Cân nặng (kg) / [Chiều cao (m)]^2.
Đối với người trưởng thành khu vực Châu Á - Thái Bình Dương (áp dụng trong sàng lọc đái tháo đường tại Việt Nam theo Quyết định 3087/QĐ-BYT):
- Nhẹ cân (thiếu cân): BMI < 18,5 kg/m2
- Bình thường: 18,5 <= BMI <...";

MERGE (n:Entity:KnowledgeSource:Document {id: "DOC_KB_17"})
SET n.doc_id = "KB-17",
    n.name = "[KB-17] Tổng quan về bệnh đái tháo đường - BS.CKII Nguyễn Xuân Thắng (Bệnh viện Đa khoa Quốc tế Vinmec)",
    n.title = "Tổng quan về bệnh đái tháo đường - BS.CKII Nguyễn Xuân Thắng (Bệnh viện Đa khoa Quốc tế Vinmec)",
    n.language = "vi",
    n.topic = "diagnosis_management",
    n.url = "https://www.vinmec.com/vie/bai-viet/tong-quan-ve-benh-dai-thao-duong-vi",
    n.page_count = 4,
    n.review_status = "approved",
    n.license_status = "approved";

MERGE (n:Entity:DocumentSection {id: "DOC_KB_17_S1"})
SET n.doc_id = "KB-17",
    n.page = 1,
    n.name = "KB-17 - 1. Bệnh đái tháo đường là gì và Phân loại",
    n.section = "1. Bệnh đái tháo đường là gì và Phân loại",
    n.text_excerpt = "Bài viết chuyên môn bởi Bác sĩ chuyên khoa II Nguyễn Xuân Thắng - Phó khoa Khám bệnh & Nội khoa kiêm Trưởng Đơn nguyên Nội trú Nội, Bệnh viện Đa khoa Quốc tế Vinmec Central Park.
Bệnh đái tháo đường (ĐTĐ) là bệnh rối loạn chuyển hóa không đồng nhất, có đặc điểm tăng glucose huyết do khiếm khuyết về tiết insulin, về tác...";

MERGE (n:Entity:DocumentSection {id: "DOC_KB_17_S2"})
SET n.doc_id = "KB-17",
    n.page = 2,
    n.name = "KB-17 - 2. Tiêu chuẩn chẩn đoán đái tháo đường và tiền đái tháo đường (ADA & WHO)",
    n.section = "2. Tiêu chuẩn chẩn đoán đái tháo đường và tiền đái tháo đường (ADA & WHO)",
    n.text_excerpt = "Tiêu chuẩn chẩn đoán đái tháo đường (theo Hiệp Hội Đái tháo đường Mỹ – ADA) dựa vào 1 trong 4 tiêu chuẩn:
a) Glucose huyết tương lúc đói (FPG) >= 126 mg/dL (hay 7,0 mmol/L), nhịn ăn ít nhất 8 giờ (thường qua đêm 8 - 14 giờ). Trong thực tế tại Việt Nam nên định lượng FPG 2 lần >= 126 mg/dL.
b) Glucose huyết tương ở thời...";

MERGE (n:Entity:DocumentSection {id: "DOC_KB_17_S3"})
SET n.doc_id = "KB-17",
    n.page = 3,
    n.name = "KB-17 - 3. Triệu chứng lâm sàng và Biến chứng mạn tính của đái tháo đường",
    n.section = "3. Triệu chứng lâm sàng và Biến chứng mạn tính của đái tháo đường",
    n.text_excerpt = "Triệu chứng điển hình của đái tháo đường gồm: đi tiểu thường xuyên, cảm thấy rất khát, cảm thấy rất đói ngay cả khi đang ăn, mệt mỏi nhiều, nhìn mờ, chậm lành vết thương/vết loét, giảm cân ngay cả khi ăn nhiều hơn (đặc trưng ĐTĐ type 1), ngứa ran/đau/tê ở tay hoặc chân (đặc trưng ĐTĐ type 2).
Các biến chứng mạn tính ng...";

MERGE (n:Entity:DocumentSection {id: "DOC_KB_17_S4"})
SET n.doc_id = "KB-17",
    n.page = 4,
    n.name = "KB-17 - 4. Đối tượng và yếu tố nguy cơ cần tầm soát sớm đái tháo đường",
    n.section = "4. Đối tượng và yếu tố nguy cơ cần tầm soát sớm đái tháo đường",
    n.text_excerpt = "Cần tầm soát đái tháo đường ở: (1) Người từ 45 tuổi trở lên (ngay cả khi không có triệu chứng); hoặc (2) Người lớn có BMI >= 23 kg/m2 (hoặc cân nặng > 120% cân nặng lý tưởng) kèm ít nhất 1 trong 10 yếu tố nguy cơ sau:
1. Ít vận động thể lực;
2. Gia đình thế hệ cận kề (bố, mẹ, anh chị em ruột) mắc đái tháo đường;
3. Tăn...";

MERGE (n:Entity:Disease:MetabolicDisease {id: "DISEASE_DAI_THAO_DUONG"})
SET n.name = "Bệnh đái tháo đường",
    n.aliases = ["Tiểu đường", "Đái tháo đường", "Diabetes Mellitus", "ĐTĐ"],
    n.definition = "Bệnh rối loạn chuyển hóa không đồng nhất, có đặc điểm tăng glucose huyết mạn tính do khiếm khuyết về tiết insulin, về tác động của insulin hoặc cả hai.",
    n.affected_metabolism = ["Carbohydrate", "Protide", "Lipide"],
    n.global_blindness_share = "2.6% tổng số ca mù lòa toàn cầu",
    n.amputation_risk_multiplier = 25,
    n.cvd_stroke_risk_multiplier = "2 - 3 lần",
    n.source_docs = ["KB-01", "KB-10", "KB-12", "KB-17"];

MERGE (n:Entity:Condition:PreDisease {id: "CONDITION_TIEN_DTD"})
SET n.name = "Tiền đái tháo đường",
    n.aliases = ["Prediabetes", "Tiền tiểu đường"],
    n.description = "Tình trạng rối loạn chuyển hóa glucose cao hơn bình thường nhưng chưa đủ tiêu chuẩn chẩn đoán đái tháo đường (bao gồm IFG 100-125 mg/dL, IGT 140-199 mg/dL hoặc HbA1c 5.7% - 6.4%).",
    n.source_docs = ["KB-03", "KB-17"];

MERGE (n:Entity:DiseaseType {id: "TYPE_DTD_TYPE_1"})
SET n.name = "Đái tháo đường type 1 (Típ 1)",
    n.aliases = ["Tiểu đường type 1", "Type 1 Diabetes"],
    n.mechanism = "Phá hủy tế bào beta tụy, dẫn đến thiếu insulin tuyệt đối",
    n.distinctive_feature = "Giảm cân ngay cả khi đang ăn nhiều hơn",
    n.source_docs = ["KB-01", "KB-10", "KB-17"];

MERGE (n:Entity:DiseaseType {id: "TYPE_DTD_TYPE_2"})
SET n.name = "Đái tháo đường type 2 (Típ 2)",
    n.aliases = ["Tiểu đường type 2", "Type 2 Diabetes"],
    n.mechanism = "Giảm chức năng tế bào beta tụy tiến triển trên nền tảng đề kháng insulin (chiếm đa số ca bệnh)",
    n.distinctive_feature = "Triệu chứng có thể nhẹ không nhận biết được; thường kèm ngứa ran, đau hoặc tê ở tay/chân",
    n.source_docs = ["KB-01", "KB-02", "KB-10", "KB-11", "KB-12", "KB-17"];

MERGE (n:Entity:DiseaseType {id: "TYPE_DTD_THAI_KY"})
SET n.name = "Đái tháo đường thai kỳ",
    n.aliases = ["Tiểu đường thai kỳ", "Gestational Diabetes Mellitus (GDM)"],
    n.mechanism = "Chẩn đoán trong 3 tháng giữa hoặc 3 tháng cuối của thai kỳ (tầm soát ở tuần 24 - 28) và không có bằng chứng về ĐTĐ type 1, type 2 trước đó",
    n.source_docs = ["KB-01", "KB-06", "KB-17"];

MERGE (n:Entity:DiseaseType {id: "TYPE_DTD_NGUYEN_NHAN_KHAC"})
SET n.name = "Đái tháo đường do các nguyên nhân đặc hiệu khác",
    n.mechanism = "Đái tháo đường sơ sinh hoặc do sử dụng thuốc và hóa chất (sử dụng glucocorticoid, điều trị HIV/AIDS, hoặc sau cấy ghép mô)",
    n.secondary_causes = ["Đái tháo đường sơ sinh", "Sử dụng glucocorticoid", "Điều trị HIV/AIDS", "Sau cấy ghép mô"],
    n.source_docs = ["KB-01", "KB-17"];

MERGE (n:Entity:Condition:AcuteEmergency {id: "COND_HA_DUONG_HUYET"})
SET n.name = "Hạ glucose huyết (Hạ đường huyết)",
    n.levels = ["Mức độ 1 (cảnh báo): < 70 mg/dL (3.9 mmol/L) và >= 54 mg/dL (3.0 mmol/L)", "Mức độ 2 (có ý nghĩa lâm sàng): < 54 mg/dL (3.0 mmol/L)", "Mức độ 3 (nặng): Rối loạn ý thức hoặc thể chất nặng cần người khác hỗ trợ cấp cứu 115"],
    n.source_docs = ["KB-01", "KB-11"];

MERGE (n:Entity:Condition:AcuteEmergency {id: "COND_CAP_CUU_DKA_HHS"})
SET n.name = "Cấp cứu tăng đường huyết cấp tính (DKA và HHS)",
    n.description = "Nhiễm toan ceton (DKA) và Tăng áp lực thẩm thấu do tăng đường huyết (HHS): đường huyết > 250 - 300 mg/dL (> 13.9 - 16.7 mmol/L) kèm nôn ói, đau bụng, thở Kussmaul, hơi thở mùi ceton, lú lẫn, hôn mê",
    n.source_docs = ["KB-01", "KB-11"];

MERGE (n:Entity:Pathophysiology {id: "PATHO_KHIEM_KHUYET_TIET_INSULIN"})
SET n.name = "Khiếm khuyết tiết insulin",
    n.description = "Tế bào beta tuyến tụy bị phá hủy hoặc suy giảm chức năng làm giảm/mất tiết insulin",
    n.source_docs = ["KB-01", "KB-10", "KB-17"];

MERGE (n:Entity:Pathophysiology {id: "PATHO_DE_KHANG_INSULIN"})
SET n.name = "Khiếm khuyết tác động của insulin (Đề kháng insulin)",
    n.description = "Mô cơ thể giảm nhạy cảm với insulin, biểu hiện lâm sàng qua béo phì, dấu gai đen",
    n.source_docs = ["KB-01", "KB-10", "KB-17"];

MERGE (n:Entity:Pathophysiology {id: "PATHO_TANG_GLUCOSE_MAN_TINH"})
SET n.name = "Tăng glucose huyết mạn tính",
    n.description = "Tăng glucose máu kéo dài gây rối loạn chuyển hóa carbohydrate, protide, lipide và tổn thương đa cơ quan",
    n.source_docs = ["KB-01", "KB-10", "KB-17"];

MERGE (n:Entity:Organ:BodySystem {id: "ORGAN_TIM_MACH"})
SET n.name = "Tim và hệ mạch máu";

MERGE (n:Entity:Organ {id: "ORGAN_THAN"})
SET n.name = "Thận (Cầu thận)";

MERGE (n:Entity:Organ {id: "ORGAN_MAT"})
SET n.name = "Mắt (Đáy mắt & Võng mạc)";

MERGE (n:Entity:Organ:BodySystem {id: "ORGAN_THAN_KINH"})
SET n.name = "Hệ thần kinh";

MERGE (n:Entity:Organ {id: "ORGAN_RANG"})
SET n.name = "Răng và mô nha chu";

MERGE (n:Entity:Organ:BodyPart {id: "ORGAN_CHI_BAN_CHAN"})
SET n.name = "Chi dưới và bàn chân";

MERGE (n:Entity:DiagnosticCriterion {id: "DIAG_DTD_FPG"})
SET n.code = "ADA_BYT_CRITERION_A",
    n.name = "Glucose huyết tương lúc đói (FPG) chẩn đoán ĐTĐ",
    n.test_type = "Fasting Plasma Glucose (FPG)",
    n.threshold_mg_dl = ">= 126 mg/dL",
    n.threshold_mmol_l = ">= 7.0 mmol/L",
    n.preparation = "Nhịn ăn ít nhất 8 giờ (qua đêm 8 - 14 giờ; chỉ uống nước lọc/nước đun sôi để nguội)",
    n.vietnam_practice = "Định lượng glucose huyết tương lúc đói 2 lần >= 126 mg/dL (7.0 mmol/L)",
    n.repeat_rule = "Lặp lại lần 2 sau 1 - 7 ngày nếu không có triệu chứng kinh điển",
    n.source_docs = ["KB-01", "KB-12", "KB-17"];

MERGE (n:Entity:DiagnosticCriterion {id: "DIAG_DTD_OGTT"})
SET n.code = "ADA_BYT_CRITERION_B",
    n.name = "Nghiệm pháp dung nạp glucose đường uống 2 giờ (75g OGTT) chẩn đoán ĐTĐ",
    n.test_type = "2-hour 75g Oral Glucose Tolerance Test (OGTT)",
    n.threshold_mg_dl = ">= 200 mg/dL",
    n.threshold_mmol_l = ">= 11.1 mmol/L",
    n.preparation = "Theo hướng dẫn WHO: Nhịn đói từ nửa đêm, uống 75g glucose hòa tan trong 250-300 ml nước trong 5 phút; 3 ngày trước ăn khẩu phần 150-200g carbohydrate/ngày",
    n.repeat_rule = "Lặp lại lần 2 sau 1 - 7 ngày nếu không có triệu chứng kinh điển",
    n.source_docs = ["KB-01", "KB-12", "KB-17"];

MERGE (n:Entity:DiagnosticCriterion {id: "DIAG_DTD_HBA1C"})
SET n.code = "ADA_BYT_CRITERION_C",
    n.name = "HbA1c chẩn đoán ĐTĐ",
    n.test_type = "HbA1c",
    n.threshold_percent = ">= 6.5%",
    n.threshold_mmol_mol = ">= 48 mmol/mol",
    n.requirement = "Thực hiện tại phòng xét nghiệm được chuẩn hóa quốc tế (NGSP); phản ánh đường huyết 2 - 3 tháng (đời sống hồng cầu ~120 ngày)",
    n.source_docs = ["KB-01", "KB-09", "KB-12", "KB-17"];

MERGE (n:Entity:DiagnosticCriterion {id: "DIAG_DTD_RANDOM_GLUCOSE"})
SET n.code = "ADA_BYT_CRITERION_D",
    n.name = "Glucose huyết tương bất kỳ kèm triệu chứng kinh điển",
    n.test_type = "Random Plasma Glucose",
    n.threshold_mg_dl = ">= 200 mg/dL",
    n.threshold_mmol_l = ">= 11.1 mmol/L",
    n.condition = "Kèm triệu chứng kinh điển của tăng glucose huyết (tiểu nhiều, uống nhiều, ăn nhiều, sụt cân không rõ nguyên nhân)",
    n.source_docs = ["KB-01", "KB-17"];

MERGE (n:Entity:DiagnosticCriterion:PrediabetesCriterion {id: "DIAG_PRE_IFG"})
SET n.code = "IFG",
    n.name = "Rối loạn glucose huyết đói (IFG)",
    n.english_name = "Impaired Fasting Glucose",
    n.test_type = "Fasting Plasma Glucose (FPG)",
    n.range_mg_dl = "100 - 125 mg/dL",
    n.range_mmol_l = "5.6 - 6.9 mmol/L",
    n.source_docs = ["KB-03", "KB-17"];

MERGE (n:Entity:DiagnosticCriterion:PrediabetesCriterion {id: "DIAG_PRE_IGT"})
SET n.code = "IGT",
    n.name = "Rối loạn dung nạp glucose (IGT)",
    n.english_name = "Impaired Glucose Tolerance",
    n.test_type = "2-hour 75g OGTT",
    n.range_mg_dl = "140 - 199 mg/dL",
    n.range_mmol_l = "7.8 - 11.0 mmol/L",
    n.source_docs = ["KB-03", "KB-17"];

MERGE (n:Entity:DiagnosticCriterion:PrediabetesCriterion {id: "DIAG_PRE_HBA1C"})
SET n.code = "PRE_HBA1C",
    n.name = "HbA1c ngưỡng tiền đái tháo đường",
    n.test_type = "HbA1c",
    n.range_percent = "5.7% - 6.4%",
    n.range_mmol_mol = "39 - 47 mmol/mol",
    n.source_docs = ["KB-03", "KB-17"];

MERGE (n:Entity:DiagnosticCriterion:GestationalCriterion {id: "DIAG_GDM_OGTT_24_28W"})
SET n.code = "GDM_IADPSG_WHO",
    n.name = "Tiêu chuẩn chẩn đoán Đái tháo đường thai kỳ (OGTT 75g ở tuần thai 24 - 28)",
    n.fasting_threshold = ">= 92 mg/dL (5.1 mmol/L)",
    n.one_hour_threshold = ">= 180 mg/dL (10.0 mmol/L)",
    n.two_hour_threshold = ">= 153 mg/dL (8.5 mmol/L)",
    n.warning = "Không được áp dụng ngưỡng của người trưởng thành không mang thai để đánh giá cho thai phụ",
    n.source_docs = ["KB-06"];

MERGE (n:Entity:ClinicalRule {id: "RULE_UNIT_CONVERSION"})
SET n.name = "Quy tắc chuyển đổi đơn vị Glucose huyết tương (mmol/L <-> mg/dL)",
    n.formula = "1 mmol/L = 18 mg/dL",
    n.safety_rule = "Hệ thống không bao giờ tự đoán đơn vị thiếu vì 7.0 mmol/L là 126 mg/dL nhưng 7.0 mg/dL là hạ đường huyết tử vong",
    n.source_docs = ["KB-12"];

MERGE (n:Entity:ClinicalTarget {id: "TARGET_GLYCEMIC_ADULT"})
SET n.name = "Mục tiêu kiểm soát đường huyết và chuyển hóa ở người trưởng thành không mang thai",
    n.hba1c_target = "< 7.0% (cá thể hóa theo tuổi và bệnh đồng mắc)",
    n.preprandial_glucose = "80 - 130 mg/dL (4.4 - 7.2 mmol/L)",
    n.postprandial_glucose = "< 180 mg/dL (< 10.0 mmol/L) sau ăn 1 - 2 giờ",
    n.bp_target = "< 140/90 mmHg (hoặc < 130/80 mmHg nếu có bệnh thận/nguy cơ tim mạch cao)",
    n.source_docs = ["KB-01", "KB-02", "KB-14"];

MERGE (n:Entity:ClinicalRule:Anthropometry {id: "BMI_ASIAN_CLASSIFICATION"})
SET n.name = "Phân loại Chỉ số Khối cơ thể (BMI) cho người Châu Á - Thái Bình Dương",
    n.formula = "BMI = Cân nặng (kg) / [Chiều cao (m)]^2",
    n.categories = ["Thiếu cân: BMI < 18.5 kg/m2", "Bình thường: 18.5 <= BMI < 23.0 kg/m2", "Thừa cân: 23.0 <= BMI < 25.0 kg/m2", "Béo phì độ I: 25.0 <= BMI < 30.0 kg/m2", "Béo phì độ II: BMI >= 30.0 kg/m2"],
    n.source_docs = ["KB-16", "KB-03", "KB-17"];

MERGE (n:Entity:Symptom {id: "SYM_TIEU_NHIEU"})
SET n.name = "Đi tiểu thường xuyên (Tiểu nhiều)",
    n.is_classic_hyperglycemia_symptom = true,
    n.source_docs = ["KB-01", "KB-17"];

MERGE (n:Entity:Symptom {id: "SYM_KHAT_NHIEU"})
SET n.name = "Cảm thấy rất khát (Uống nhiều)",
    n.is_classic_hyperglycemia_symptom = true,
    n.source_docs = ["KB-01", "KB-17"];

MERGE (n:Entity:Symptom {id: "SYM_DOI_NHIEU"})
SET n.name = "Cảm thấy rất đói ngay cả khi đang ăn (Ăn nhiều)",
    n.is_classic_hyperglycemia_symptom = true,
    n.source_docs = ["KB-01", "KB-17"];

MERGE (n:Entity:Symptom {id: "SYM_GIAM_CAN"})
SET n.name = "Giảm cân không rõ nguyên nhân / Giảm cân ngay cả khi ăn nhiều hơn",
    n.is_classic_hyperglycemia_symptom = true,
    n.associated_subtype = "Đái tháo đường type 1",
    n.source_docs = ["KB-01", "KB-17"];

MERGE (n:Entity:Symptom {id: "SYM_MET_MOI"})
SET n.name = "Mệt mỏi nhiều",
    n.is_classic_hyperglycemia_symptom = false,
    n.source_docs = ["KB-17"];

MERGE (n:Entity:Symptom {id: "SYM_NHIN_MO"})
SET n.name = "Nhìn mờ",
    n.is_classic_hyperglycemia_symptom = false,
    n.source_docs = ["KB-01", "KB-05", "KB-17"];

MERGE (n:Entity:Symptom {id: "SYM_CHAM_LANH_VET_THUONG"})
SET n.name = "Chậm lành các vết thương hoặc vết loét",
    n.is_classic_hyperglycemia_symptom = false,
    n.source_docs = ["KB-04", "KB-17"];

MERGE (n:Entity:Symptom {id: "SYM_TE_BI_TAY_CHAN"})
SET n.name = "Ngứa ran, đau, hoặc tê ở tay hoặc chân",
    n.is_classic_hyperglycemia_symptom = false,
    n.associated_subtype = "Đái tháo đường type 2",
    n.source_docs = ["KB-04", "KB-17"];

MERGE (n:Entity:Complication {id: "COMP_TIM_MACH"})
SET n.name = "Biến chứng tim mạch do đái tháo đường (ASCVD, Nhồi máu cơ tim, Đột quỵ, Suy tim)",
    n.manifestations = ["Bệnh động mạch vành", "Nhồi máu cơ tim", "Đột quỵ", "Suy tim"],
    n.severity = "Nguyên nhân phổ biến nhất gây tử vong ở người đái tháo đường (tăng nguy cơ 2 - 3 lần)",
    n.aggravating_factors = ["Huyết áp cao", "Cholesterol cao", "Glucose máu cao"],
    n.source_docs = ["KB-01", "KB-02", "KB-14", "KB-17"];

MERGE (n:Entity:Complication {id: "COMP_THAN"})
SET n.name = "Biến chứng thận do đái tháo đường (Bệnh thận đái tháo đường / CKD)",
    n.mechanism = "Tổn thương các mạch máu nhỏ ở cầu thận làm giảm mức lọc cầu thận (eGFR) và suy thận",
    n.manifestations = ["Bệnh thận mạn (CKD)", "Suy giảm chức năng thận", "Suy thận giai đoạn cuối"],
    n.severity = "Một trong những nguyên nhân hàng đầu gây suy thận",
    n.source_docs = ["KB-01", "KB-02", "KB-14", "KB-17"];

MERGE (n:Entity:Complication {id: "COMP_THAN_KINH"})
SET n.name = "Biến chứng thần kinh & Loét bàn chân đái tháo đường",
    n.mechanism = "Tổn thương hệ thần kinh ngoại biên và tự chủ khi glucose máu và huyết áp quá cao",
    n.manifestations = ["Bệnh lý thần kinh ngoại biên (đau, ngứa ran, mất cảm giác ở bàn chân/chi)", "Loét bàn chân và nhiễm trùng nghiêm trọng dẫn đến cắt cụt chi dưới", "Rối loạn tiêu hóa và rối loạn cương dương"],
    n.severity = "Nguy cơ cắt cụt chi cao gấp 25 lần so với người không mắc đái tháo đường",
    n.source_docs = ["KB-01", "KB-04", "KB-14", "KB-17"];

MERGE (n:Entity:Complication {id: "COMP_MAT_VONG_MAC"})
SET n.name = "Biến chứng mắt (Bệnh võng mạc đái tháo đường)",
    n.mechanism = "Tổn thương tích tụ lâu dài của các mạch máu nhỏ trong võng mạc do đường huyết, huyết áp và cholesterol cao",
    n.manifestations = ["Bệnh võng mạc tiểu đường", "Giảm thị lực", "Mù lòa"],
    n.severity = "Chiếm khoảng 2.6% tổng số ca mù lòa trên toàn cầu",
    n.source_docs = ["KB-01", "KB-05", "KB-14", "KB-17"];

MERGE (n:Entity:Complication {id: "COMP_NHIEM_KHUAN_RANG"})
SET n.name = "Nhiễm khuẩn và bệnh lý răng miệng",
    n.manifestations = ["Tăng nguy cơ mắc các bệnh nhiễm khuẩn", "Tổn thương răng và mô nha chu"],
    n.severity = "Làm nặng thêm tình trạng kiểm soát đường huyết",
    n.source_docs = ["KB-17"];

MERGE (n:Entity:ScreeningGroup {id: "SCREEN_OVERWEIGHT_ADULT"})
SET n.name = "Người lớn thừa cân/béo phì có yếu tố nguy cơ (QĐ 3087/QĐ-BYT & Vinmec)",
    n.bmi_criterion = "BMI >= 23 kg/m2 (hoặc cân nặng > 120% cân nặng lý tưởng)",
    n.condition = "Kèm theo ít nhất 1 trong 10 yếu tố nguy cơ đái tháo đường",
    n.source_docs = ["KB-03", "KB-16", "KB-17"];

MERGE (n:Entity:ScreeningGroup {id: "SCREEN_AGE_45_PLUS"})
SET n.name = "Người từ 45 tuổi trở lên",
    n.age_criterion = ">= 45 tuổi",
    n.condition = "Thực hiện xét nghiệm phát hiện sớm đái tháo đường ngay cả khi không có dấu hiệu/triệu chứng",
    n.source_docs = ["KB-17"];

MERGE (n:Entity:ScreeningGroup:ClinicalTool {id: "SCREEN_QD3087_SCORE"})
SET n.name = "Bảng điểm đánh giá nguy cơ đái tháo đường típ 2 (Quyết định 3087/QĐ-BYT)",
    n.bmi_criterion = "Chấm điểm theo Tuổi (0-3đ), Giới tính (0-1đ), ĐTĐ thai kỳ (0-1đ), Gia đình (0-1đ), Tăng HA (0-1đ), Vận động (0-1đ), BMI châu Á (0-3đ)",
    n.condition = "Tổng điểm >= 5 điểm: Nguy cơ cao mắc tiền ĐTĐ hoặc ĐTĐ típ 2, khuyến nghị xét nghiệm máu",
    n.source_docs = ["KB-03"];

MERGE (n:Entity:RiskFactor {id: "RF_IT_VAN_DONG"})
SET n.name = "Ít vận động thể lực (< 150 phút/tuần)",
    n.category = "Lối sống",
    n.source_docs = ["KB-03", "KB-08", "KB-17"];

MERGE (n:Entity:RiskFactor {id: "RF_TIEN_SU_GIA_DINH"})
SET n.name = "Gia đình có người bị đái tháo đường thế hệ cận kề",
    n.detail = "Bố, mẹ, anh chị em ruột mắc đái tháo đường",
    n.category = "Di truyền / Gia đình",
    n.source_docs = ["KB-03", "KB-17"];

MERGE (n:Entity:RiskFactor {id: "RF_TANG_HUYET_AP"})
SET n.name = "Tăng huyết áp",
    n.threshold = "Huyết áp tâm thu >= 140 mmHg và/hoặc tâm trương >= 90 mmHg hoặc đang dùng thuốc hạ huyết áp",
    n.category = "Bệnh lý đồng mắc",
    n.source_docs = ["KB-03", "KB-17"];

MERGE (n:Entity:RiskFactor {id: "RF_ROI_LOAN_LIPID"})
SET n.name = "Rối loạn lipid máu (HDL thấp / Triglyceride cao)",
    n.threshold = "HDL cholesterol < 35 mg/dL (0.9 mmol/L) và/hoặc Triglyceride > 250 mg/dL (2.82 mmol/L)",
    n.category = "Chuyển hóa",
    n.source_docs = ["KB-17"];

MERGE (n:Entity:RiskFactor {id: "RF_VONG_BUNG_TO"})
SET n.name = "Vùng bụng to (Béo bụng)",
    n.threshold = "Nam >= 90 cm, Nữ >= 80 cm",
    n.category = "Nhân trắc học",
    n.source_docs = ["KB-17"];

MERGE (n:Entity:RiskFactor {id: "RF_BUONG_TRUNG_DA_NANG"})
SET n.name = "Phụ nữ bị hội chứng buồng trứng đa nang (PCOS)",
    n.category = "Nội tiết / Sản phụ khoa",
    n.source_docs = ["KB-17"];

MERGE (n:Entity:RiskFactor {id: "RF_TIEN_SU_DTD_THAI_KY"})
SET n.name = "Phụ nữ có tiền sử mắc đái tháo đường thai kỳ",
    n.category = "Tiền sử sản khoa",
    n.source_docs = ["KB-03", "KB-06", "KB-17"];

MERGE (n:Entity:RiskFactor {id: "RF_TIEN_SU_TIEN_DTD"})
SET n.name = "Tiền sử HbA1c >= 5.7% (39 mmol/mol), rối loạn glucose huyết đói (IFG) hoặc rối loạn dung nạp glucose (IGT)",
    n.threshold = "HbA1c >= 5.7%, IFG hoặc IGT ở lần xét nghiệm trước",
    n.category = "Tiền sử xét nghiệm",
    n.source_docs = ["KB-03", "KB-17"];

MERGE (n:Entity:RiskFactor {id: "RF_DAU_HIEU_DE_KHANG_INSULIN"})
SET n.name = "Có dấu hiệu đề kháng insulin trên lâm sàng (béo phì, dấu gai đen)",
    n.category = "Lâm sàng",
    n.source_docs = ["KB-17"];

MERGE (n:Entity:RiskFactor {id: "RF_BENH_TIM_MACH_XO_VUA"})
SET n.name = "Tiền sử có bệnh tim mạch do xơ vữa động mạch (ASCVD)",
    n.category = "Tiền sử tim mạch",
    n.source_docs = ["KB-02", "KB-17"];

MERGE (n:Entity:ManagementMeasure:Prevention {id: "PREV_KIEM_SOAT_CHI_SO"})
SET n.name = "Duy trì đường máu (HbA1c < 7%), huyết áp (< 140/90 hoặc < 130/80 mmHg) và cholesterol bình thường",
    n.benefit = "Trì hoãn và ngăn ngừa các biến chứng mạch máu lớn (tim mạch, đột quỵ) và mạch máu nhỏ (thận, thần kinh, võng mạc)",
    n.source_docs = ["KB-01", "KB-02", "KB-05", "KB-14", "KB-17"];

MERGE (n:Entity:ManagementMeasure:Prevention {id: "PREV_CHAM_SOC_BAN_CHAN"})
SET n.name = "5 bước chăm sóc bàn chân hàng ngày (QĐ 1530/QĐ-BYT) và theo dõi đa chuyên khoa (Vinmec)",
    n.steps = ["1. Kiểm tra bàn chân mỗi ngày (kể cả kẽ ngón và lòng bàn chân)", "2. Rửa chân bằng nước ấm (< 37 độ C), lau khô kẽ ngón", "3. Thoa kem dưỡng ẩm vùng da khô nhưng không bôi vào kẽ ngón", "4. Cắt móng chân ngang, không tự dùng vật sắc nhọn cắt chai chân", "5. Mang tất mềm và giày dép vừa vặn, không đi chân trần"],
    n.benefit = "Phát hiện sớm tổn thương mất cảm giác, ngăn ngừa loét bàn chân và cắt cụt chi dưới",
    n.source_docs = ["KB-04", "KB-11", "KB-17"];

MERGE (n:Entity:ManagementMeasure:Prevention {id: "PREV_KHAM_MAT_DINH_KY"})
SET n.name = "Khám/chụp đáy mắt tầm soát ngay khi chẩn đoán ĐTĐ típ 2 và định kỳ hàng năm (QĐ 2558/QĐ-BYT)",
    n.benefit = "Phát hiện và quản lý sớm bệnh võng mạc đái tháo đường, ngăn ngừa mù lòa",
    n.source_docs = ["KB-05", "KB-11", "KB-17"];

MERGE (n:Entity:ManagementMeasure:NutritionGuide {id: "PREV_DINH_DUONG_PLATE_METHOD"})
SET n.name = "Phương pháp Đĩa ăn (Plate Method 20-23 cm) & Đếm Carbohydrate (Viện Dinh dưỡng & CDC)",
    n.rules = ["1/2 đĩa: Rau củ không chứa tinh bột (rau cải, bông cải xanh, dưa chuột, cà chua)", "1/4 đĩa: Đạm nạc (cá, thịt gia cầm bỏ da, đậu phụ, trứng)", "1/4 đĩa: Tinh bột giàu chất xơ / GI thấp (gạo lứt, yến mạch, ngũ cốc nguyên hạt)", "1 đơn vị trao đổi carbohydrate (1 serving) = 15 gam carbohydrate; ăn rau trước cơm giúp giảm đỉnh đường huyết sau ăn"],
    n.benefit = "Kiểm soát đường huyết sau ăn, duy trì cân nặng hợp lý",
    n.source_docs = ["KB-07", "KB-13", "KB-17"];

MERGE (n:Entity:ManagementMeasure:NutritionGuide {id: "PREV_DINH_DUONG_GI_WHO"})
SET n.name = "Chọn thực phẩm chỉ số đường huyết thấp (GI <= 55) & Chế độ ăn lành mạnh WHO",
    n.rules = ["GI thấp (<= 55): gạo lứt, yến mạch, đậu đỗ, táo, bưởi, rau xanh; hạn chế GI cao (>= 70)", "Giới hạn đường tự do < 10% tổng năng lượng (tối ưu < 5%)", "Giới hạn lượng muối < 5g/ngày (~2g natri) và ăn >= 400g (5 khẩu phần) rau quả mỗi ngày"],
    n.benefit = "Dự phòng bệnh không lây nhiễm (NCD) và ổn định đường huyết",
    n.source_docs = ["KB-07", "KB-15"];

MERGE (n:Entity:ManagementMeasure:LifestyleGuide {id: "PREV_VAN_DONG_THE_LUC"})
SET n.name = "Vận động thể lực >= 150 phút/tuần & Giảm 5% - 7% cân nặng (QĐ 3087/QĐ-BYT & WHO)",
    n.rules = ["Tập aerobic cường độ trung bình >= 150 phút/tuần (chia >= 3 ngày/tuần, không nghỉ quá 2 ngày liên tiếp)", "Kết hợp tập kháng lực 2 - 3 buổi/tuần ở các ngày không liên tiếp", "Mỗi 30 phút ngồi tĩnh tại nên đứng dậy đi lại nhẹ nhàng 2 - 3 phút", "Giảm 5% - 7% cân nặng ban đầu nếu thừa cân/béo phì (BMI >= 23 kg/m2)"],
    n.benefit = "Tăng độ nhạy insulin của mô cơ, giảm HbA1c và ngăn tiến triển từ tiền ĐTĐ sang ĐTĐ típ 2",
    n.source_docs = ["KB-03", "KB-08"];

MERGE (n:Entity:ManagementMeasure:MonitoringGuide {id: "PREV_THEO_DOI_SMBG_HBA1C"})
SET n.name = "Tự theo dõi đường huyết mao mạch tại nhà (SMBG) kết hợp xét nghiệm HbA1c định kỳ",
    n.benefit = "Đánh giá đáp ứng với bữa ăn, vận động và phát hiện sớm hạ/tăng đường huyết cấp tính",
    n.source_docs = ["KB-09", "KB-14"];

MERGE (n:Entity:ManagementMeasure:EmergencyProtocol {id: "PREV_XU_TRI_HA_DUONG_HUYET_15_15"})
SET n.name = "Quy tắc 15-15 xử trí hạ đường huyết & Cấp cứu 115 (QĐ 5481/QĐ-BYT)",
    n.benefit = "Khi người bệnh còn tỉnh và nuốt được: dùng 15g carbohydrate hấp thu nhanh và đo lại sau 15 phút. Khi lơ mơ, co giật hoặc bất tỉnh: tuyệt đối không đổ đồ ăn/uống vào miệng và gọi cấp cứu 115 ngay",
    n.source_docs = ["KB-01", "KB-11"];

// 3. KHỞI TẠO CÁC QUAN HỆ (RELATIONSHIPS)
MATCH (a:Entity {id: "AUTHOR_NGUYEN_XUAN_THANG"}), (b:Entity {id: "ORG_VINMEC"}) MERGE (a)-[:AFFILIATED_WITH]->(b);
MATCH (a:Entity {id: "DOC_KB_01"}), (b:Entity {id: "ORG_BYT"}) MERGE (a)-[:PUBLISHED_BY]->(b);
MATCH (a:Entity {id: "DOC_KB_01"}), (b:Entity {id: "DOC_KB_01_S1"}) MERGE (a)-[:HAS_SECTION {page: 5}]->(b);
MATCH (a:Entity {id: "DOC_KB_01"}), (b:Entity {id: "DOC_KB_01_S2"}) MERGE (a)-[:HAS_SECTION {page: 8}]->(b);
MATCH (a:Entity {id: "DOC_KB_01"}), (b:Entity {id: "DOC_KB_01_S3"}) MERGE (a)-[:HAS_SECTION {page: 19}]->(b);
MATCH (a:Entity {id: "DOC_KB_01"}), (b:Entity {id: "DOC_KB_01_S4"}) MERGE (a)-[:HAS_SECTION {page: 42}]->(b);
MATCH (a:Entity {id: "DOC_KB_01"}), (b:Entity {id: "DOC_KB_01_S5"}) MERGE (a)-[:HAS_SECTION {page: 48}]->(b);
MATCH (a:Entity {id: "DOC_KB_02"}), (b:Entity {id: "ORG_BYT"}) MERGE (a)-[:PUBLISHED_BY]->(b);
MATCH (a:Entity {id: "DOC_KB_02"}), (b:Entity {id: "DOC_KB_02_S1"}) MERGE (a)-[:HAS_SECTION {page: 2}]->(b);
MATCH (a:Entity {id: "DOC_KB_03"}), (b:Entity {id: "ORG_BYT"}) MERGE (a)-[:PUBLISHED_BY]->(b);
MATCH (a:Entity {id: "DOC_KB_03"}), (b:Entity {id: "DOC_KB_03_S1"}) MERGE (a)-[:HAS_SECTION {page: 4}]->(b);
MATCH (a:Entity {id: "DOC_KB_03"}), (b:Entity {id: "DOC_KB_03_S2"}) MERGE (a)-[:HAS_SECTION {page: 6}]->(b);
MATCH (a:Entity {id: "DOC_KB_03"}), (b:Entity {id: "DOC_KB_03_S3"}) MERGE (a)-[:HAS_SECTION {page: 10}]->(b);
MATCH (a:Entity {id: "DOC_KB_04"}), (b:Entity {id: "ORG_BYT"}) MERGE (a)-[:PUBLISHED_BY]->(b);
MATCH (a:Entity {id: "DOC_KB_04"}), (b:Entity {id: "DOC_KB_04_S1"}) MERGE (a)-[:HAS_SECTION {page: 7}]->(b);
MATCH (a:Entity {id: "DOC_KB_05"}), (b:Entity {id: "ORG_BYT"}) MERGE (a)-[:PUBLISHED_BY]->(b);
MATCH (a:Entity {id: "DOC_KB_05"}), (b:Entity {id: "DOC_KB_05_S1"}) MERGE (a)-[:HAS_SECTION {page: 6}]->(b);
MATCH (a:Entity {id: "DOC_KB_06"}), (b:Entity {id: "ORG_BYT"}) MERGE (a)-[:PUBLISHED_BY]->(b);
MATCH (a:Entity {id: "DOC_KB_06"}), (b:Entity {id: "DOC_KB_06_S1"}) MERGE (a)-[:HAS_SECTION {page: 9}]->(b);
MATCH (a:Entity {id: "DOC_KB_07"}), (b:Entity {id: "ORG_BYT"}) MERGE (a)-[:PUBLISHED_BY]->(b);
MATCH (a:Entity {id: "DOC_KB_07"}), (b:Entity {id: "DOC_KB_07_S1"}) MERGE (a)-[:HAS_SECTION {page: 3}]->(b);
MATCH (a:Entity {id: "DOC_KB_07"}), (b:Entity {id: "DOC_KB_07_S2"}) MERGE (a)-[:HAS_SECTION {page: 5}]->(b);
MATCH (a:Entity {id: "DOC_KB_08"}), (b:Entity {id: "ORG_WHO"}) MERGE (a)-[:PUBLISHED_BY]->(b);
MATCH (a:Entity {id: "DOC_KB_08"}), (b:Entity {id: "DOC_KB_08_S1"}) MERGE (a)-[:HAS_SECTION {page: 4}]->(b);
MATCH (a:Entity {id: "DOC_KB_09"}), (b:Entity {id: "ORG_CDC"}) MERGE (a)-[:PUBLISHED_BY]->(b);
MATCH (a:Entity {id: "DOC_KB_09"}), (b:Entity {id: "DOC_KB_09_S1"}) MERGE (a)-[:HAS_SECTION {page: 2}]->(b);
MATCH (a:Entity {id: "DOC_KB_10"}), (b:Entity {id: "ORG_WHO"}) MERGE (a)-[:PUBLISHED_BY]->(b);
MATCH (a:Entity {id: "DOC_KB_10"}), (b:Entity {id: "DOC_KB_10_S1"}) MERGE (a)-[:HAS_SECTION {page: 11}]->(b);
MATCH (a:Entity {id: "DOC_KB_11"}), (b:Entity {id: "ORG_WHO"}) MERGE (a)-[:PUBLISHED_BY]->(b);
MATCH (a:Entity {id: "DOC_KB_11"}), (b:Entity {id: "DOC_KB_11_S1"}) MERGE (a)-[:HAS_SECTION {page: 25}]->(b);
MATCH (a:Entity {id: "DOC_KB_12"}), (b:Entity {id: "ORG_WHO"}) MERGE (a)-[:PUBLISHED_BY]->(b);
MATCH (a:Entity {id: "DOC_KB_12"}), (b:Entity {id: "DOC_KB_12_S1"}) MERGE (a)-[:HAS_SECTION {page: 14}]->(b);
MATCH (a:Entity {id: "DOC_KB_13"}), (b:Entity {id: "ORG_CDC"}) MERGE (a)-[:PUBLISHED_BY]->(b);
MATCH (a:Entity {id: "DOC_KB_13"}), (b:Entity {id: "DOC_KB_13_S1"}) MERGE (a)-[:HAS_SECTION {page: 1}]->(b);
MATCH (a:Entity {id: "DOC_KB_14"}), (b:Entity {id: "ORG_CDC"}) MERGE (a)-[:PUBLISHED_BY]->(b);
MATCH (a:Entity {id: "DOC_KB_14"}), (b:Entity {id: "DOC_KB_14_S1"}) MERGE (a)-[:HAS_SECTION {page: 2}]->(b);
MATCH (a:Entity {id: "DOC_KB_15"}), (b:Entity {id: "ORG_WHO"}) MERGE (a)-[:PUBLISHED_BY]->(b);
MATCH (a:Entity {id: "DOC_KB_15"}), (b:Entity {id: "DOC_KB_15_S1"}) MERGE (a)-[:HAS_SECTION {page: 3}]->(b);
MATCH (a:Entity {id: "DOC_KB_16"}), (b:Entity {id: "ORG_WHO"}) MERGE (a)-[:PUBLISHED_BY]->(b);
MATCH (a:Entity {id: "DOC_KB_16"}), (b:Entity {id: "DOC_KB_16_S1"}) MERGE (a)-[:HAS_SECTION {page: 18}]->(b);
MATCH (a:Entity {id: "DOC_KB_17"}), (b:Entity {id: "ORG_VINMEC"}) MERGE (a)-[:PUBLISHED_BY]->(b);
MATCH (a:Entity {id: "DOC_KB_17"}), (b:Entity {id: "AUTHOR_NGUYEN_XUAN_THANG"}) MERGE (a)-[:WRITTEN_BY]->(b);
MATCH (a:Entity {id: "DOC_KB_17"}), (b:Entity {id: "DOC_KB_17_S1"}) MERGE (a)-[:HAS_SECTION {page: 1}]->(b);
MATCH (a:Entity {id: "DOC_KB_17"}), (b:Entity {id: "DOC_KB_17_S2"}) MERGE (a)-[:HAS_SECTION {page: 2}]->(b);
MATCH (a:Entity {id: "DOC_KB_17"}), (b:Entity {id: "DOC_KB_17_S3"}) MERGE (a)-[:HAS_SECTION {page: 3}]->(b);
MATCH (a:Entity {id: "DOC_KB_17"}), (b:Entity {id: "DOC_KB_17_S4"}) MERGE (a)-[:HAS_SECTION {page: 4}]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "TYPE_DTD_TYPE_1"}) MERGE (a)-[:HAS_SUBTYPE]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "TYPE_DTD_TYPE_2"}) MERGE (a)-[:HAS_SUBTYPE]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "TYPE_DTD_THAI_KY"}) MERGE (a)-[:HAS_SUBTYPE]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "TYPE_DTD_NGUYEN_NHAN_KHAC"}) MERGE (a)-[:HAS_SUBTYPE]->(b);
MATCH (a:Entity {id: "CONDITION_TIEN_DTD"}), (b:Entity {id: "DISEASE_DAI_THAO_DUONG"}) MERGE (a)-[:PRECURSOR_OF]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "COND_HA_DUONG_HUYET"}) MERGE (a)-[:HAS_ACUTE_EMERGENCY]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "COND_CAP_CUU_DKA_HHS"}) MERGE (a)-[:HAS_ACUTE_EMERGENCY]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "PATHO_KHIEM_KHUYET_TIET_INSULIN"}) MERGE (a)-[:CAUSED_BY_MECHANISM]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "PATHO_DE_KHANG_INSULIN"}) MERGE (a)-[:CAUSED_BY_MECHANISM]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "PATHO_TANG_GLUCOSE_MAN_TINH"}) MERGE (a)-[:CHARACTERIZED_BY]->(b);
MATCH (a:Entity {id: "TYPE_DTD_TYPE_1"}), (b:Entity {id: "PATHO_KHIEM_KHUYET_TIET_INSULIN"}) MERGE (a)-[:CAUSED_BY_MECHANISM {detail: "Phá hủy tế bào beta tụy gây thiếu insulin tuyệt đối"}]->(b);
MATCH (a:Entity {id: "TYPE_DTD_TYPE_2"}), (b:Entity {id: "PATHO_DE_KHANG_INSULIN"}) MERGE (a)-[:CAUSED_BY_MECHANISM {detail: "Giảm chức năng tế bào beta tụy trên nền tảng đề kháng insulin"}]->(b);
MATCH (a:Entity {id: "TYPE_DTD_TYPE_2"}), (b:Entity {id: "PATHO_KHIEM_KHUYET_TIET_INSULIN"}) MERGE (a)-[:CAUSED_BY_MECHANISM {detail: "Giảm chức năng tế bào beta tụy tiến triển"}]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "ORGAN_TIM_MACH"}) MERGE (a)-[:AFFECTS_ORGAN]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "ORGAN_THAN"}) MERGE (a)-[:AFFECTS_ORGAN]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "ORGAN_MAT"}) MERGE (a)-[:AFFECTS_ORGAN]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "ORGAN_THAN_KINH"}) MERGE (a)-[:AFFECTS_ORGAN]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "ORGAN_RANG"}) MERGE (a)-[:AFFECTS_ORGAN]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "ORGAN_CHI_BAN_CHAN"}) MERGE (a)-[:AFFECTS_ORGAN]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "DIAG_DTD_FPG"}) MERGE (a)-[:DIAGNOSED_BY {standard: "ADA / Bộ Y tế / WHO"}]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "DIAG_DTD_OGTT"}) MERGE (a)-[:DIAGNOSED_BY {standard: "ADA / Bộ Y tế / WHO"}]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "DIAG_DTD_HBA1C"}) MERGE (a)-[:DIAGNOSED_BY {standard: "ADA / Bộ Y tế / WHO"}]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "DIAG_DTD_RANDOM_GLUCOSE"}) MERGE (a)-[:DIAGNOSED_BY {standard: "ADA / Bộ Y tế"}]->(b);
MATCH (a:Entity {id: "TYPE_DTD_THAI_KY"}), (b:Entity {id: "DIAG_GDM_OGTT_24_28W"}) MERGE (a)-[:DIAGNOSED_BY {standard: "QĐ 6064/QĐ-BYT & IADPSG/WHO"}]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "TARGET_GLYCEMIC_ADULT"}) MERGE (a)-[:HAS_TREATMENT_TARGET]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "RULE_UNIT_CONVERSION"}) MERGE (a)-[:GOVERNED_BY_RULE]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "BMI_ASIAN_CLASSIFICATION"}) MERGE (a)-[:GOVERNED_BY_RULE]->(b);
MATCH (a:Entity {id: "DIAG_DTD_FPG"}), (b:Entity {id: "ORG_ADA"}) MERGE (a)-[:STANDARDIZED_BY]->(b);
MATCH (a:Entity {id: "DIAG_DTD_OGTT"}), (b:Entity {id: "ORG_ADA"}) MERGE (a)-[:STANDARDIZED_BY]->(b);
MATCH (a:Entity {id: "DIAG_DTD_OGTT"}), (b:Entity {id: "ORG_WHO"}) MERGE (a)-[:PROTOCOL_BY]->(b);
MATCH (a:Entity {id: "DIAG_DTD_HBA1C"}), (b:Entity {id: "ORG_ADA"}) MERGE (a)-[:STANDARDIZED_BY]->(b);
MATCH (a:Entity {id: "DIAG_DTD_RANDOM_GLUCOSE"}), (b:Entity {id: "ORG_ADA"}) MERGE (a)-[:STANDARDIZED_BY]->(b);
MATCH (a:Entity {id: "CONDITION_TIEN_DTD"}), (b:Entity {id: "DIAG_PRE_IFG"}) MERGE (a)-[:DIAGNOSED_BY]->(b);
MATCH (a:Entity {id: "CONDITION_TIEN_DTD"}), (b:Entity {id: "DIAG_PRE_IGT"}) MERGE (a)-[:DIAGNOSED_BY]->(b);
MATCH (a:Entity {id: "CONDITION_TIEN_DTD"}), (b:Entity {id: "DIAG_PRE_HBA1C"}) MERGE (a)-[:DIAGNOSED_BY]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "SYM_TIEU_NHIEU"}) MERGE (a)-[:HAS_SYMPTOM {type: "Triệu chứng kinh điển"}]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "SYM_KHAT_NHIEU"}) MERGE (a)-[:HAS_SYMPTOM {type: "Triệu chứng kinh điển"}]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "SYM_DOI_NHIEU"}) MERGE (a)-[:HAS_SYMPTOM {type: "Triệu chứng kinh điển"}]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "SYM_GIAM_CAN"}) MERGE (a)-[:HAS_SYMPTOM {type: "Triệu chứng kinh điển"}]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "SYM_MET_MOI"}) MERGE (a)-[:HAS_SYMPTOM]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "SYM_NHIN_MO"}) MERGE (a)-[:HAS_SYMPTOM]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "SYM_CHAM_LANH_VET_THUONG"}) MERGE (a)-[:HAS_SYMPTOM]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "SYM_TE_BI_TAY_CHAN"}) MERGE (a)-[:HAS_SYMPTOM]->(b);
MATCH (a:Entity {id: "TYPE_DTD_TYPE_1"}), (b:Entity {id: "SYM_GIAM_CAN"}) MERGE (a)-[:CHARACTERISTIC_SYMPTOM]->(b);
MATCH (a:Entity {id: "TYPE_DTD_TYPE_2"}), (b:Entity {id: "SYM_TE_BI_TAY_CHAN"}) MERGE (a)-[:CHARACTERISTIC_SYMPTOM]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "COMP_TIM_MACH"}) MERGE (a)-[:CAUSES_COMPLICATION]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "COMP_THAN"}) MERGE (a)-[:CAUSES_COMPLICATION]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "COMP_THAN_KINH"}) MERGE (a)-[:CAUSES_COMPLICATION]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "COMP_MAT_VONG_MAC"}) MERGE (a)-[:CAUSES_COMPLICATION]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "COMP_NHIEM_KHUAN_RANG"}) MERGE (a)-[:CAUSES_COMPLICATION]->(b);
MATCH (a:Entity {id: "COMP_TIM_MACH"}), (b:Entity {id: "ORGAN_TIM_MACH"}) MERGE (a)-[:DAMAGES_ORGAN]->(b);
MATCH (a:Entity {id: "COMP_THAN"}), (b:Entity {id: "ORGAN_THAN"}) MERGE (a)-[:DAMAGES_ORGAN]->(b);
MATCH (a:Entity {id: "COMP_THAN_KINH"}), (b:Entity {id: "ORGAN_THAN_KINH"}) MERGE (a)-[:DAMAGES_ORGAN]->(b);
MATCH (a:Entity {id: "COMP_THAN_KINH"}), (b:Entity {id: "ORGAN_CHI_BAN_CHAN"}) MERGE (a)-[:DAMAGES_ORGAN]->(b);
MATCH (a:Entity {id: "COMP_MAT_VONG_MAC"}), (b:Entity {id: "ORGAN_MAT"}) MERGE (a)-[:DAMAGES_ORGAN]->(b);
MATCH (a:Entity {id: "COMP_NHIEM_KHUAN_RANG"}), (b:Entity {id: "ORGAN_RANG"}) MERGE (a)-[:DAMAGES_ORGAN]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "SCREEN_OVERWEIGHT_ADULT"}) MERGE (a)-[:REQUIRES_SCREENING_FOR]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "SCREEN_AGE_45_PLUS"}) MERGE (a)-[:REQUIRES_SCREENING_FOR]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "SCREEN_QD3087_SCORE"}) MERGE (a)-[:REQUIRES_SCREENING_FOR]->(b);
MATCH (a:Entity {id: "SCREEN_OVERWEIGHT_ADULT"}), (b:Entity {id: "RF_IT_VAN_DONG"}) MERGE (a)-[:INCLUDES_RISK_FACTOR]->(b);
MATCH (a:Entity {id: "SCREEN_OVERWEIGHT_ADULT"}), (b:Entity {id: "RF_TIEN_SU_GIA_DINH"}) MERGE (a)-[:INCLUDES_RISK_FACTOR]->(b);
MATCH (a:Entity {id: "SCREEN_OVERWEIGHT_ADULT"}), (b:Entity {id: "RF_TANG_HUYET_AP"}) MERGE (a)-[:INCLUDES_RISK_FACTOR]->(b);
MATCH (a:Entity {id: "SCREEN_OVERWEIGHT_ADULT"}), (b:Entity {id: "RF_ROI_LOAN_LIPID"}) MERGE (a)-[:INCLUDES_RISK_FACTOR]->(b);
MATCH (a:Entity {id: "SCREEN_OVERWEIGHT_ADULT"}), (b:Entity {id: "RF_VONG_BUNG_TO"}) MERGE (a)-[:INCLUDES_RISK_FACTOR]->(b);
MATCH (a:Entity {id: "SCREEN_OVERWEIGHT_ADULT"}), (b:Entity {id: "RF_BUONG_TRUNG_DA_NANG"}) MERGE (a)-[:INCLUDES_RISK_FACTOR]->(b);
MATCH (a:Entity {id: "SCREEN_OVERWEIGHT_ADULT"}), (b:Entity {id: "RF_TIEN_SU_DTD_THAI_KY"}) MERGE (a)-[:INCLUDES_RISK_FACTOR]->(b);
MATCH (a:Entity {id: "SCREEN_OVERWEIGHT_ADULT"}), (b:Entity {id: "RF_TIEN_SU_TIEN_DTD"}) MERGE (a)-[:INCLUDES_RISK_FACTOR]->(b);
MATCH (a:Entity {id: "SCREEN_OVERWEIGHT_ADULT"}), (b:Entity {id: "RF_DAU_HIEU_DE_KHANG_INSULIN"}) MERGE (a)-[:INCLUDES_RISK_FACTOR]->(b);
MATCH (a:Entity {id: "SCREEN_OVERWEIGHT_ADULT"}), (b:Entity {id: "RF_BENH_TIM_MACH_XO_VUA"}) MERGE (a)-[:INCLUDES_RISK_FACTOR]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "RF_IT_VAN_DONG"}) MERGE (a)-[:HAS_RISK_FACTOR]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "RF_TIEN_SU_GIA_DINH"}) MERGE (a)-[:HAS_RISK_FACTOR]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "RF_TANG_HUYET_AP"}) MERGE (a)-[:HAS_RISK_FACTOR]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "RF_ROI_LOAN_LIPID"}) MERGE (a)-[:HAS_RISK_FACTOR]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "RF_VONG_BUNG_TO"}) MERGE (a)-[:HAS_RISK_FACTOR]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "RF_BUONG_TRUNG_DA_NANG"}) MERGE (a)-[:HAS_RISK_FACTOR]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "RF_TIEN_SU_DTD_THAI_KY"}) MERGE (a)-[:HAS_RISK_FACTOR]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "RF_TIEN_SU_TIEN_DTD"}) MERGE (a)-[:HAS_RISK_FACTOR]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "RF_DAU_HIEU_DE_KHANG_INSULIN"}) MERGE (a)-[:HAS_RISK_FACTOR]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "RF_BENH_TIM_MACH_XO_VUA"}) MERGE (a)-[:HAS_RISK_FACTOR]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "PREV_KIEM_SOAT_CHI_SO"}) MERGE (a)-[:MANAGED_BY]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "PREV_CHAM_SOC_BAN_CHAN"}) MERGE (a)-[:MANAGED_BY]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "PREV_KHAM_MAT_DINH_KY"}) MERGE (a)-[:MANAGED_BY]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "PREV_DINH_DUONG_PLATE_METHOD"}) MERGE (a)-[:MANAGED_BY]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "PREV_DINH_DUONG_GI_WHO"}) MERGE (a)-[:MANAGED_BY]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "PREV_VAN_DONG_THE_LUC"}) MERGE (a)-[:MANAGED_BY]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "PREV_THEO_DOI_SMBG_HBA1C"}) MERGE (a)-[:MANAGED_BY]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "PREV_XU_TRI_HA_DUONG_HUYET_15_15"}) MERGE (a)-[:MANAGED_BY]->(b);
MATCH (a:Entity {id: "CONDITION_TIEN_DTD"}), (b:Entity {id: "PREV_VAN_DONG_THE_LUC"}) MERGE (a)-[:MANAGED_BY]->(b);
MATCH (a:Entity {id: "CONDITION_TIEN_DTD"}), (b:Entity {id: "PREV_DINH_DUONG_PLATE_METHOD"}) MERGE (a)-[:MANAGED_BY]->(b);
MATCH (a:Entity {id: "COND_HA_DUONG_HUYET"}), (b:Entity {id: "PREV_XU_TRI_HA_DUONG_HUYET_15_15"}) MERGE (a)-[:MANAGED_BY]->(b);
MATCH (a:Entity {id: "PREV_KIEM_SOAT_CHI_SO"}), (b:Entity {id: "COMP_TIM_MACH"}) MERGE (a)-[:PREVENTS_COMPLICATION]->(b);
MATCH (a:Entity {id: "PREV_KIEM_SOAT_CHI_SO"}), (b:Entity {id: "COMP_THAN"}) MERGE (a)-[:PREVENTS_COMPLICATION]->(b);
MATCH (a:Entity {id: "PREV_KIEM_SOAT_CHI_SO"}), (b:Entity {id: "COMP_THAN_KINH"}) MERGE (a)-[:PREVENTS_COMPLICATION]->(b);
MATCH (a:Entity {id: "PREV_KIEM_SOAT_CHI_SO"}), (b:Entity {id: "COMP_MAT_VONG_MAC"}) MERGE (a)-[:PREVENTS_COMPLICATION]->(b);
MATCH (a:Entity {id: "PREV_CHAM_SOC_BAN_CHAN"}), (b:Entity {id: "COMP_THAN_KINH"}) MERGE (a)-[:PREVENTS_COMPLICATION]->(b);
MATCH (a:Entity {id: "PREV_KHAM_MAT_DINH_KY"}), (b:Entity {id: "COMP_MAT_VONG_MAC"}) MERGE (a)-[:PREVENTS_COMPLICATION]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "DOC_KB_01"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-01"}]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "DOC_KB_10"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-10"}]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "DOC_KB_12"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-12"}]->(b);
MATCH (a:Entity {id: "DISEASE_DAI_THAO_DUONG"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "CONDITION_TIEN_DTD"}), (b:Entity {id: "DOC_KB_03"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-03"}]->(b);
MATCH (a:Entity {id: "CONDITION_TIEN_DTD"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "TYPE_DTD_TYPE_1"}), (b:Entity {id: "DOC_KB_01"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-01"}]->(b);
MATCH (a:Entity {id: "TYPE_DTD_TYPE_1"}), (b:Entity {id: "DOC_KB_10"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-10"}]->(b);
MATCH (a:Entity {id: "TYPE_DTD_TYPE_1"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "TYPE_DTD_TYPE_2"}), (b:Entity {id: "DOC_KB_01"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-01"}]->(b);
MATCH (a:Entity {id: "TYPE_DTD_TYPE_2"}), (b:Entity {id: "DOC_KB_02"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-02"}]->(b);
MATCH (a:Entity {id: "TYPE_DTD_TYPE_2"}), (b:Entity {id: "DOC_KB_10"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-10"}]->(b);
MATCH (a:Entity {id: "TYPE_DTD_TYPE_2"}), (b:Entity {id: "DOC_KB_11"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-11"}]->(b);
MATCH (a:Entity {id: "TYPE_DTD_TYPE_2"}), (b:Entity {id: "DOC_KB_12"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-12"}]->(b);
MATCH (a:Entity {id: "TYPE_DTD_TYPE_2"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "TYPE_DTD_THAI_KY"}), (b:Entity {id: "DOC_KB_01"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-01"}]->(b);
MATCH (a:Entity {id: "TYPE_DTD_THAI_KY"}), (b:Entity {id: "DOC_KB_06"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-06"}]->(b);
MATCH (a:Entity {id: "TYPE_DTD_THAI_KY"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "TYPE_DTD_NGUYEN_NHAN_KHAC"}), (b:Entity {id: "DOC_KB_01"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-01"}]->(b);
MATCH (a:Entity {id: "TYPE_DTD_NGUYEN_NHAN_KHAC"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "COND_HA_DUONG_HUYET"}), (b:Entity {id: "DOC_KB_01"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-01"}]->(b);
MATCH (a:Entity {id: "COND_HA_DUONG_HUYET"}), (b:Entity {id: "DOC_KB_11"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-11"}]->(b);
MATCH (a:Entity {id: "COND_CAP_CUU_DKA_HHS"}), (b:Entity {id: "DOC_KB_01"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-01"}]->(b);
MATCH (a:Entity {id: "COND_CAP_CUU_DKA_HHS"}), (b:Entity {id: "DOC_KB_11"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-11"}]->(b);
MATCH (a:Entity {id: "PATHO_KHIEM_KHUYET_TIET_INSULIN"}), (b:Entity {id: "DOC_KB_01"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-01"}]->(b);
MATCH (a:Entity {id: "PATHO_KHIEM_KHUYET_TIET_INSULIN"}), (b:Entity {id: "DOC_KB_10"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-10"}]->(b);
MATCH (a:Entity {id: "PATHO_KHIEM_KHUYET_TIET_INSULIN"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "PATHO_DE_KHANG_INSULIN"}), (b:Entity {id: "DOC_KB_01"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-01"}]->(b);
MATCH (a:Entity {id: "PATHO_DE_KHANG_INSULIN"}), (b:Entity {id: "DOC_KB_10"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-10"}]->(b);
MATCH (a:Entity {id: "PATHO_DE_KHANG_INSULIN"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "PATHO_TANG_GLUCOSE_MAN_TINH"}), (b:Entity {id: "DOC_KB_01"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-01"}]->(b);
MATCH (a:Entity {id: "PATHO_TANG_GLUCOSE_MAN_TINH"}), (b:Entity {id: "DOC_KB_10"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-10"}]->(b);
MATCH (a:Entity {id: "PATHO_TANG_GLUCOSE_MAN_TINH"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "DIAG_DTD_FPG"}), (b:Entity {id: "DOC_KB_01"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-01"}]->(b);
MATCH (a:Entity {id: "DIAG_DTD_FPG"}), (b:Entity {id: "DOC_KB_12"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-12"}]->(b);
MATCH (a:Entity {id: "DIAG_DTD_FPG"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "DIAG_DTD_OGTT"}), (b:Entity {id: "DOC_KB_01"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-01"}]->(b);
MATCH (a:Entity {id: "DIAG_DTD_OGTT"}), (b:Entity {id: "DOC_KB_12"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-12"}]->(b);
MATCH (a:Entity {id: "DIAG_DTD_OGTT"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "DIAG_DTD_HBA1C"}), (b:Entity {id: "DOC_KB_01"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-01"}]->(b);
MATCH (a:Entity {id: "DIAG_DTD_HBA1C"}), (b:Entity {id: "DOC_KB_09"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-09"}]->(b);
MATCH (a:Entity {id: "DIAG_DTD_HBA1C"}), (b:Entity {id: "DOC_KB_12"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-12"}]->(b);
MATCH (a:Entity {id: "DIAG_DTD_HBA1C"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "DIAG_DTD_RANDOM_GLUCOSE"}), (b:Entity {id: "DOC_KB_01"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-01"}]->(b);
MATCH (a:Entity {id: "DIAG_DTD_RANDOM_GLUCOSE"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "DIAG_PRE_IFG"}), (b:Entity {id: "DOC_KB_03"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-03"}]->(b);
MATCH (a:Entity {id: "DIAG_PRE_IFG"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "DIAG_PRE_IGT"}), (b:Entity {id: "DOC_KB_03"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-03"}]->(b);
MATCH (a:Entity {id: "DIAG_PRE_IGT"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "DIAG_PRE_HBA1C"}), (b:Entity {id: "DOC_KB_03"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-03"}]->(b);
MATCH (a:Entity {id: "DIAG_PRE_HBA1C"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "DIAG_GDM_OGTT_24_28W"}), (b:Entity {id: "DOC_KB_06"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-06"}]->(b);
MATCH (a:Entity {id: "RULE_UNIT_CONVERSION"}), (b:Entity {id: "DOC_KB_12"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-12"}]->(b);
MATCH (a:Entity {id: "TARGET_GLYCEMIC_ADULT"}), (b:Entity {id: "DOC_KB_01"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-01"}]->(b);
MATCH (a:Entity {id: "TARGET_GLYCEMIC_ADULT"}), (b:Entity {id: "DOC_KB_02"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-02"}]->(b);
MATCH (a:Entity {id: "TARGET_GLYCEMIC_ADULT"}), (b:Entity {id: "DOC_KB_14"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-14"}]->(b);
MATCH (a:Entity {id: "BMI_ASIAN_CLASSIFICATION"}), (b:Entity {id: "DOC_KB_16"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-16"}]->(b);
MATCH (a:Entity {id: "BMI_ASIAN_CLASSIFICATION"}), (b:Entity {id: "DOC_KB_03"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-03"}]->(b);
MATCH (a:Entity {id: "BMI_ASIAN_CLASSIFICATION"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "SYM_TIEU_NHIEU"}), (b:Entity {id: "DOC_KB_01"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-01"}]->(b);
MATCH (a:Entity {id: "SYM_TIEU_NHIEU"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "SYM_KHAT_NHIEU"}), (b:Entity {id: "DOC_KB_01"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-01"}]->(b);
MATCH (a:Entity {id: "SYM_KHAT_NHIEU"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "SYM_DOI_NHIEU"}), (b:Entity {id: "DOC_KB_01"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-01"}]->(b);
MATCH (a:Entity {id: "SYM_DOI_NHIEU"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "SYM_GIAM_CAN"}), (b:Entity {id: "DOC_KB_01"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-01"}]->(b);
MATCH (a:Entity {id: "SYM_GIAM_CAN"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "SYM_MET_MOI"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "SYM_NHIN_MO"}), (b:Entity {id: "DOC_KB_01"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-01"}]->(b);
MATCH (a:Entity {id: "SYM_NHIN_MO"}), (b:Entity {id: "DOC_KB_05"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-05"}]->(b);
MATCH (a:Entity {id: "SYM_NHIN_MO"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "SYM_CHAM_LANH_VET_THUONG"}), (b:Entity {id: "DOC_KB_04"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-04"}]->(b);
MATCH (a:Entity {id: "SYM_CHAM_LANH_VET_THUONG"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "SYM_TE_BI_TAY_CHAN"}), (b:Entity {id: "DOC_KB_04"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-04"}]->(b);
MATCH (a:Entity {id: "SYM_TE_BI_TAY_CHAN"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "COMP_TIM_MACH"}), (b:Entity {id: "DOC_KB_01"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-01"}]->(b);
MATCH (a:Entity {id: "COMP_TIM_MACH"}), (b:Entity {id: "DOC_KB_02"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-02"}]->(b);
MATCH (a:Entity {id: "COMP_TIM_MACH"}), (b:Entity {id: "DOC_KB_14"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-14"}]->(b);
MATCH (a:Entity {id: "COMP_TIM_MACH"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "COMP_THAN"}), (b:Entity {id: "DOC_KB_01"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-01"}]->(b);
MATCH (a:Entity {id: "COMP_THAN"}), (b:Entity {id: "DOC_KB_02"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-02"}]->(b);
MATCH (a:Entity {id: "COMP_THAN"}), (b:Entity {id: "DOC_KB_14"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-14"}]->(b);
MATCH (a:Entity {id: "COMP_THAN"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "COMP_THAN_KINH"}), (b:Entity {id: "DOC_KB_01"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-01"}]->(b);
MATCH (a:Entity {id: "COMP_THAN_KINH"}), (b:Entity {id: "DOC_KB_04"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-04"}]->(b);
MATCH (a:Entity {id: "COMP_THAN_KINH"}), (b:Entity {id: "DOC_KB_14"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-14"}]->(b);
MATCH (a:Entity {id: "COMP_THAN_KINH"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "COMP_MAT_VONG_MAC"}), (b:Entity {id: "DOC_KB_01"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-01"}]->(b);
MATCH (a:Entity {id: "COMP_MAT_VONG_MAC"}), (b:Entity {id: "DOC_KB_05"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-05"}]->(b);
MATCH (a:Entity {id: "COMP_MAT_VONG_MAC"}), (b:Entity {id: "DOC_KB_14"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-14"}]->(b);
MATCH (a:Entity {id: "COMP_MAT_VONG_MAC"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "COMP_NHIEM_KHUAN_RANG"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "SCREEN_OVERWEIGHT_ADULT"}), (b:Entity {id: "DOC_KB_03"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-03"}]->(b);
MATCH (a:Entity {id: "SCREEN_OVERWEIGHT_ADULT"}), (b:Entity {id: "DOC_KB_16"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-16"}]->(b);
MATCH (a:Entity {id: "SCREEN_OVERWEIGHT_ADULT"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "SCREEN_AGE_45_PLUS"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "SCREEN_QD3087_SCORE"}), (b:Entity {id: "DOC_KB_03"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-03"}]->(b);
MATCH (a:Entity {id: "RF_IT_VAN_DONG"}), (b:Entity {id: "DOC_KB_03"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-03"}]->(b);
MATCH (a:Entity {id: "RF_IT_VAN_DONG"}), (b:Entity {id: "DOC_KB_08"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-08"}]->(b);
MATCH (a:Entity {id: "RF_IT_VAN_DONG"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "RF_TIEN_SU_GIA_DINH"}), (b:Entity {id: "DOC_KB_03"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-03"}]->(b);
MATCH (a:Entity {id: "RF_TIEN_SU_GIA_DINH"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "RF_TANG_HUYET_AP"}), (b:Entity {id: "DOC_KB_03"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-03"}]->(b);
MATCH (a:Entity {id: "RF_TANG_HUYET_AP"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "RF_ROI_LOAN_LIPID"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "RF_VONG_BUNG_TO"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "RF_BUONG_TRUNG_DA_NANG"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "RF_TIEN_SU_DTD_THAI_KY"}), (b:Entity {id: "DOC_KB_03"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-03"}]->(b);
MATCH (a:Entity {id: "RF_TIEN_SU_DTD_THAI_KY"}), (b:Entity {id: "DOC_KB_06"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-06"}]->(b);
MATCH (a:Entity {id: "RF_TIEN_SU_DTD_THAI_KY"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "RF_TIEN_SU_TIEN_DTD"}), (b:Entity {id: "DOC_KB_03"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-03"}]->(b);
MATCH (a:Entity {id: "RF_TIEN_SU_TIEN_DTD"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "RF_DAU_HIEU_DE_KHANG_INSULIN"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "RF_BENH_TIM_MACH_XO_VUA"}), (b:Entity {id: "DOC_KB_02"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-02"}]->(b);
MATCH (a:Entity {id: "RF_BENH_TIM_MACH_XO_VUA"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "PREV_KIEM_SOAT_CHI_SO"}), (b:Entity {id: "DOC_KB_01"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-01"}]->(b);
MATCH (a:Entity {id: "PREV_KIEM_SOAT_CHI_SO"}), (b:Entity {id: "DOC_KB_02"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-02"}]->(b);
MATCH (a:Entity {id: "PREV_KIEM_SOAT_CHI_SO"}), (b:Entity {id: "DOC_KB_05"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-05"}]->(b);
MATCH (a:Entity {id: "PREV_KIEM_SOAT_CHI_SO"}), (b:Entity {id: "DOC_KB_14"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-14"}]->(b);
MATCH (a:Entity {id: "PREV_KIEM_SOAT_CHI_SO"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "PREV_CHAM_SOC_BAN_CHAN"}), (b:Entity {id: "DOC_KB_04"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-04"}]->(b);
MATCH (a:Entity {id: "PREV_CHAM_SOC_BAN_CHAN"}), (b:Entity {id: "DOC_KB_11"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-11"}]->(b);
MATCH (a:Entity {id: "PREV_CHAM_SOC_BAN_CHAN"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "PREV_KHAM_MAT_DINH_KY"}), (b:Entity {id: "DOC_KB_05"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-05"}]->(b);
MATCH (a:Entity {id: "PREV_KHAM_MAT_DINH_KY"}), (b:Entity {id: "DOC_KB_11"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-11"}]->(b);
MATCH (a:Entity {id: "PREV_KHAM_MAT_DINH_KY"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "PREV_DINH_DUONG_PLATE_METHOD"}), (b:Entity {id: "DOC_KB_07"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-07"}]->(b);
MATCH (a:Entity {id: "PREV_DINH_DUONG_PLATE_METHOD"}), (b:Entity {id: "DOC_KB_13"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-13"}]->(b);
MATCH (a:Entity {id: "PREV_DINH_DUONG_PLATE_METHOD"}), (b:Entity {id: "DOC_KB_17"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-17"}]->(b);
MATCH (a:Entity {id: "PREV_DINH_DUONG_GI_WHO"}), (b:Entity {id: "DOC_KB_07"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-07"}]->(b);
MATCH (a:Entity {id: "PREV_DINH_DUONG_GI_WHO"}), (b:Entity {id: "DOC_KB_15"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-15"}]->(b);
MATCH (a:Entity {id: "PREV_VAN_DONG_THE_LUC"}), (b:Entity {id: "DOC_KB_03"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-03"}]->(b);
MATCH (a:Entity {id: "PREV_VAN_DONG_THE_LUC"}), (b:Entity {id: "DOC_KB_08"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-08"}]->(b);
MATCH (a:Entity {id: "PREV_THEO_DOI_SMBG_HBA1C"}), (b:Entity {id: "DOC_KB_09"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-09"}]->(b);
MATCH (a:Entity {id: "PREV_THEO_DOI_SMBG_HBA1C"}), (b:Entity {id: "DOC_KB_14"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-14"}]->(b);
MATCH (a:Entity {id: "PREV_XU_TRI_HA_DUONG_HUYET_15_15"}), (b:Entity {id: "DOC_KB_01"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-01"}]->(b);
MATCH (a:Entity {id: "PREV_XU_TRI_HA_DUONG_HUYET_15_15"}), (b:Entity {id: "DOC_KB_11"}) MERGE (a)-[:EVIDENCED_IN {doc_id: "KB-11"}]->(b);

// =============================================================================
// 4. CÁC CÂU TRUY VẤN CYPHER MẪU ĐỂ XEM KNOWLEDGE BASE TRÊN NEO4J
// =============================================================================

// [Query 1] Xem toàn bộ đồ thị tri thức (Nodes & Relationships):
// MATCH (n)-[r]->(m) RETURN n, r, m LIMIT 250;

// [Query 2] Xem tất cả 17 tài liệu nguồn (KB-01..KB-17) và các thực thể được chứng thực:
// MATCH p = (e:Entity)-[:EVIDENCED_IN]->(doc:KnowledgeSource)-[:PUBLISHED_BY]->(org:Organization) RETURN p;

// [Query 3] Xem nhánh bài viết Vinmec (KB-17), tác giả BS.CKII Nguyễn Xuân Thắng và các tri thức liên kết:
// MATCH p = (e)-[:EVIDENCED_IN]->(doc:KnowledgeSource {doc_id: 'KB-17'})-[:WRITTEN_BY|PUBLISHED_BY]->(who) RETURN p;

// [Query 4] Xem sơ đồ Chẩn đoán Đái tháo đường, Tiền đái tháo đường và Đái tháo đường thai kỳ:
// MATCH p = (d)-[:DIAGNOSED_BY|HAS_SUBTYPE|PRECURSOR_OF]->(c) RETURN p;

// [Query 5] Xem sơ đồ Biến chứng -> Cơ quan tổn thương <- Biện pháp phòng ngừa:
// MATCH p1 = (d:Disease {id: 'DISEASE_DAI_THAO_DUONG'})-[:CAUSES_COMPLICATION]->(comp:Complication)-[:DAMAGES_ORGAN]->(org:Organ)
// OPTIONAL MATCH p2 = (prev:ManagementMeasure)-[:PREVENTS_COMPLICATION]->(comp)
// RETURN p1, p2;
