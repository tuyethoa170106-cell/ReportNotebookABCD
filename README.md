# Bài G, TAIMMA 2027: điện Nhật Bản sau Fukushima bằng synthetic control

Gói gồm dữ liệu, mã và bản thảo của bài *Synthetic Control Estimates Show Japan Electricity Carbon Intensity Rose by a Fifth After Fukushima and the Gap Narrowed Only in a Broad Donor Pool* (Springer CCIS, 12 đến 15 trang). Mã gốc của cô nằm trong `code/`. Bốn notebook gộp các script đó thành một chuỗi chạy trọn vẹn, có giải thích từng bước, có test case, và có đối chiếu với kết quả bàn giao.

## Cài đặt (một lần)

1. Cài Python 3.10 trở lên và VS Code, kèm hai extension Python và Jupyter.
2. Mở thư mục `TAIMMA_2027_HoaNguyen` bằng *File > Open Folder*.
3. Mở Terminal (*Terminal > New Terminal*) và chạy `pip install -r requirements.txt`. Bước này không bắt buộc: Ô 0 của mỗi notebook tự cài thư viện còn thiếu.
4. Tệp dữ liệu (khoảng 9 MB) đã có sẵn trong `data/`. Notebook_A kiểm SHA-256 của tệp; chỉ khi tệp thiếu hoặc sai mã, notebook mới tải lại, và lúc đó máy cần có mạng.

## Chạy

**Cách 1, từng notebook**: mở lần lượt `Notebook_A` → `Notebook_B` → `Notebook_C` (→ `Notebook_D`), bấm *Run All* ở mỗi notebook, chọn kernel Python đã cài ở trên.

**Cách 2, một lệnh**: `python run_all.py`. Lệnh chạy cả bốn notebook, lưu luôn kết quả vào từng notebook, và ghi nhật ký vào `report/run_log.txt`. Muốn chạy một phần: `python run_all.py B C`.

| STT | Notebook | Việc làm | Thay cho | Thời gian |
|---|---|---|---|---|
| 1 | `Notebook_A_Japan_Data.ipynb` | tải và kiểm SHA-256 dữ liệu, kiểm tệp giả thuyết, lọc nhóm nước đối chứng theo từng quy tắc, EDA | `download_data.py` | khoảng 1 phút |
| 2 | `Notebook_B_Japan_Confirmatory.ipynb` | thăm dò trên tỷ trọng hoá thạch, kiểm chứng H1 đến H6 kèm placebo, kết luận, đối chiếu với số của cô, Bảng 4 và Bảng 5 | `expG.py`, `expG2.py`, `analyzeG2.py` | khoảng 6 đến 7 phút |
| 3 | `Notebook_C_Japan_Robustness_Figures.ipynb` | nhóm nước thu nhập cao, Bảng 6, ba hình của bài, so với bản bàn giao, dò số trong bản thảo | `robG.py`, `figsG1.py`, `figsG2.py`, `pipG.py` | khoảng 1 phút |
| 4 | `Notebook_D_Japan_NewRound_H7_H9.ipynb` | vòng mới H7 đến H9; chỉ chạy phân tích khi tệp giả thuyết đã điền, đã đóng băng bằng SHA-256 và cô đã duyệt | bản sao `expG2.py`, `analyzeG2.py` | khoảng 1 phút mỗi giả thuyết |

Các script gốc vẫn chạy được như hướng dẫn của cô: vào thư mục `code` rồi gõ `python download_data.py`, `python expG.py`, … Cả hai cách đều ghi ra cùng các tệp trong `out/` và `figs/`.

## Thư mục

| STT | Thư mục hoặc tệp | Nội dung |
|---|---|---|
| 1 | `code/` | mã gốc của cô, không sửa |
| 2 | `src/synth_core.py` | các hàm synthetic control mà bốn notebook dùng chung; với tham số mặc định, kết quả trùng từng bit với `code/synth.py` |
| 3 | `data/` | `owid-energy-data.csv` (có sẵn trong gói; Notebook_A kiểm SHA-256, thiếu hoặc sai mã thì tự tải lại), `owid-energy-codebook.csv` (mô tả, đơn vị, nguồn của từng cột), `data_source.json`, `manifest.json` |
| 4 | `out/` | kết quả cùng tên với script gốc, tệp giả thuyết và mã SHA-256 |
| 5 | `out_ban_giao/`, `figs_ban_giao/` | bản kết quả và hình của cô, chép một lần ở lần chạy đầu để đối chiếu; không xoá |
| 6 | `figs/` | ba hình của bài: `p_G` (Figure 1), `r_G1` (Figure 2), `r_G2` (Figure 3), mỗi hình có bản PNG (notebook kiểm và hiện hình) và bản PDF (đưa vào bài); bảng màu truyền thống Nhật Bản, vẽ ở bề rộng in 4.8 in |
| 7 | `report/` | bảng cho bài (`table4_hypotheses.csv`, `table5_gaps.csv`, `table6_robust.csv`), các bảng kiểm tra và đối chiếu, hình EDA, `manuscript_todo.txt` |
| 8 | `ban_thao/` | bản thảo Word gốc và `…_v2.docx` (Notebook_C đọc bản v2 để dò số, bài nộp là bản LaTeX trong `bai_lncs/`); `bang_kiem_nguon.csv` (20 tài liệu tham khảo, có DOI); `Ghi_chu_sau_gia_thuyet.md` (một trang ghi chú về H1 đến H6) |
| 9 | `run_all.py`, `requirements.txt` | chạy cả chuỗi; thư viện |
| 10 | `src/check_manuscript_rules.py` | kiểm bản thảo theo các quy tắc ở mục 6 của hướng dẫn mà máy kiểm được: abstract, dấu chấm phẩy, gạch dài, số câu mỗi đoạn, cột STT, số âm trong bảng, mục cuối. Cách dùng: `python src/check_manuscript_rules.py ban_thao/Manuscript_HoaNguyen_JapanEnergy_v2.docx` |
| 11 | `src/bo_sung_danh_gia.py` | số bổ sung sau bản đánh giá ngày 09/12/2026 (post hoc, không đổi kết luận nào đã khoá): p của bước thăm dò theo đúng quy tắc của H1, p giai đoạn muộn của tỷ trọng tái tạo ở nhóm above-median income, nghiệm NNLS của H2, mức của Nhật tổng hợp. Chạy `python src/bo_sung_danh_gia.py` (khoảng 1 đến 2 phút), ghi ra `report/table_G_review.csv` |
| 12 | `CITATION.cff`, `.zenodo.json` | thông tin trích dẫn và thông tin cho Zenodo |
| 13 | `bai_lncs/` | mã nguồn LaTeX của bài LNCS (`main.tex`, `refs.bib`, `llncs.cls`, `splncs04.bst`), `hinh_bai.py` vẽ ba hình của bài vào `bai_lncs/hinh/` từ file kết quả (hình của Notebook_C trong `figs/` không đổi), `kiem_tra_bai_lncs.py`, và `main.pdf` là bài đã biên dịch. Biên dịch: `python hinh_bai.py`, rồi `xelatex main`, `bibtex main`, `xelatex main` hai lần. Kiểm số: `python kiem_tra_bai_lncs.py` ngay trong thư mục này |

## Vòng mới H7 đến H9 (đúng thứ tự, không đảo)

1. `out/G_protocol_confirmatory2.md` ghi H7 (dời năm sự kiện về 2008), H8 (giai đoạn trước 2005 đến 2010) và H9 (bỏ Bolivia, donor có trọng số lớn nhất), kèm ngưỡng. Tệp đã điền ngày 08/12/2026.
2. Tệp đã được khoá bằng Bước 2 của Notebook_D: mã SHA-256 nằm trong `out/G_protocol2.sha256`.
3. Gửi cô tệp `.md` cùng mã SHA-256. Sau khi cô duyệt, **bạn** tự viết `out/G_protocol2_approval.txt` gồm ba dòng: `Approved by: …`, `Date: …`, `SHA-256: <mã>`.
4. Chạy lại Notebook_D. Phân tích chạy và ghi `out/G4_summary.csv`, `out/G4_primary.txt`, `report/table_D_new_round.csv`.

Sửa tệp giả thuyết sau khi đã đóng băng thì Notebook_D sẽ dừng ngay. Nếu cô yêu cầu đổi ngưỡng **trước** khi chạy, xoá `out/G_protocol2.sha256`, sửa tệp, rồi làm lại từ bước 2.

## Kết quả lần chạy 07/12/2026

Mọi số và sáu kết luận ở mục 4 của hướng dẫn đều khớp: H1, H3, H4, H5, H6 đạt, H2 không đạt. Với nhóm nước giàu, H5 sẽ không đạt (tỷ số 0.71). Chi tiết lệch nhỏ so với bản bàn giao nằm trong `report/table_B_compare_handover.csv` và `report/table_C_compare_handover.csv`.
