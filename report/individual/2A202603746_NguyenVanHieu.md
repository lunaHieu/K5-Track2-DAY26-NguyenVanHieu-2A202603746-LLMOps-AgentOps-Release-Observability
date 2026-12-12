# Báo cáo cá nhân · Day26 Release gate — NguyenVanHieu-2A202603746

> Mọi nhận định phải dẫn bằng chứng của chính bạn: trace id, version/digest, metric trong report, dòng audit. Không đưa key hay dữ liệu cá nhân thật vào báo cáo.

## 1. Thông tin

- Họ tên: Nguyen Van Hieu
- MSSV (trùng `student.yaml`): 2A202603746
- Email: nguyenvanhieu040205@gmail.com
- Link repository: https://github.com/lunaHieu/K5-Track2-DAY26-NguyenVanHieu-2A202603746-LLMOps-AgentOps-Release-Observability
- Dataset version (in ra khi chạy `eval`): ds-1aff25a139
- Hệ điều hành / Python: Windows / Python 3.11.9

## 2. CP1 — Trace agent ADK

- Trace Example 1 (span tool), Example 2 (tên/tag/metadata), Example 3 (span từng agent), Example 4 (score), mỗi trace ghi trace id + ảnh hoặc link:
  - Example 1 (`invocation [hello_app]` — có span tool `say_hello`): `de719a0acb626a1500ea82b551995540` — ảnh: `submission/evidence/cp1_ex1.png`
  - Example 2 (`hello-agent-request` — tags `google-adk`, `cookbook`; metadata `example: named-trace`): `73bf6ea7cfafafa2fa30fcbd5e1de5c3` — ảnh: `submission/evidence/cp1_ex2.png`
  - Example 3 (`research-pipeline` — span riêng `agent_run [researcher]` và `agent_run [writer]`): `43b28b493fb40fc0469e92ca7e2c9476` — ảnh: `submission/evidence/cp1_ex3.png`
  - Example 4 (`adk-request` — score `user-feedback = 1`): `d4f587ea7f5e2241540ce935930dd058` — ảnh: `submission/evidence/cp1_ex4.png`
- Vì sao Example 2 phải dùng `run_async()`: `propagate_attributes(...)` gắn các thuộc tính (tên trace, tags, metadata) vào OpenTelemetry context hiện tại của coroutine đang chạy. Nếu dùng `runner.run()` (hàm đồng bộ, tự tạo event loop/thread riêng bên dưới), OTel context từ `with propagate_attributes(...)` ở luồng ngoài không được truyền vào các span con bên trong Google ADK. Dùng `async for ... in runner.run_async(...)` giữ nguyên cùng một async context nên các thuộc tính đi vào đúng trace `73bf6ea7cfafafa2fa30fcbd5e1de5c3` (`hello-agent-request`).

## 3. CP2 — Release unit và baseline

- Digest của v1: `sha256:417e8368e80dc27a` (version label trên Langfuse: `v1-417e8368`, ảnh lọc version: `submission/evidence/cp2_v1_filter.jpg`)
- Trường nào nằm trong digest, trường nào không, vì sao:
  - **Nằm trong digest (`PINNED_FIELDS`):** `model`, `params`, `prompt`, `tools`. Đây là các trường trực tiếp quyết định hành vi, đầu ra, chi phí và độ trễ của trợ lý; đổi bất kỳ trường nào trong số này đều tạo ra một phiên bản hành vi khác nên digest phải đổi.
  - **Không nằm trong digest:** `name`, `description`, `commit_message`, v.v. Đây chỉ là metadata mô tả cho con người đọc, không ảnh hưởng tới hành vi chạy của model.
- Metric baseline v1 (score và từng field, json_valid, tool_error, p95, cost):
  - Report: `submission/reports/eval-v1-417e8368.json` (`n = 20`, `scored = 20`, `judge_coverage = 100.0%`)
  - `score`: **73.3%** (`category_acc`: 95.0%, `priority_acc`: **55.0%**, `escalate_acc`: 70.0%)
  - `json_valid_rate`: 100.0% | `tool_error_rate`: 0.0% | `p95_latency_ms`: 1082.3 ms | `cost_per_item_usd`: \$0.000064
- Field yếu nhất và 2 trace minh họa (trace id + ticket id + output sai ở đâu):
  - Field yếu nhất là **`priority`** (55.0%).
  - Trace 1: `f06e28e954bd331e92fe953ed70c720d` — Ticket `T003` (_"Đơn LX571497 của tôi đặt giao tới Vinh đã trễ 5 ngày so với hẹn..."_): model dự đoán `P3`, trong khi nhãn đúng (gold) là `P1`.
  - Trace 2: `0944704a997f4d32c5adb6ef96c13f7a` — Ticket `T005` (_"Tôi chờ đơn LX776116 (tủ lạnh mini) đã quá hạn 5 ngày..."_): model dự đoán `P3`, trong khi nhãn đúng (gold) là `P2`.
- Điều gì xảy ra khi sửa `v1.yaml` sau khi đã đăng ký, và vì sao như vậy là đúng:
  - Khi thử sửa `temperature: 0.2 -> 0.3` trong `release/bundles/v1.yaml` rồi chạy `eval --label production`, CLI chặn lại và báo: `File release/bundles/v1.yaml đã bị sửa sau khi đăng ký: digest sha256:f749318531a3be89 khác sha256:417e8368e80dc27a trong registry. Version là bất biến — hoàn tác thay đổi và tạo bundle mới.` (sau đó đã hoàn tác `v1.yaml` về nguyên bản).
  - Điều này đúng vì mỗi version trong registry phải bất biến (immutable): nếu cho phép sửa nội dung `v1` tại chỗ thì nhãn `v1` không còn tương ứng với thứ đã chạy trước đó, khiến việc đối chiếu trace và rollback mất tin cậy. Muốn thay đổi phải tạo bundle mới (v2).

## 4. CP3 — Eval gate

- Lần INCONCLUSIVE: lệnh, kết quả, lý do:
  - Lệnh: `python src/run.py eval --bundle release/bundles/v1.yaml --limit 10` (lưu `submission/evidence/eval-v1-limit10.json`) rồi `python src/run.py gate --baseline submission/reports/eval-v1-417e8368.json --candidate submission/evidence/eval-v1-limit10.json` (log: `submission/evidence/cp3_gate_inconclusive.txt`).
  - Kết quả: `GATE (gate-v1): INCONCLUSIVE` (exit code `2`).
  - Lý do: `candidate n=10 < min_samples=15` (chưa đủ số mẫu tối thiểu theo `release/policy.yaml`).
- Lần thử với bundle `scratch/`: lệnh, kết quả, check nào hỏng/đạt:
  - Tạo `scratch/v1-temp.yaml` (`sha256:a20cae0b039ee835`, đổi `temperature: 0.2 -> 0.9`).
  - Lệnh: `python src/run.py eval --bundle scratch/v1-temp.yaml` rồi `python src/run.py gate --baseline submission/reports/eval-v1-417e8368.json --candidate submission/reports/eval-v1-temp-a20cae0b.json` (log: `submission/evidence/cp3_gate_scratch.txt`).
  - Kết quả: `GATE (gate-v1): FAIL` (exit code `1`).
  - Check đạt (4/5): `json_valid_rate = 1.0000 (>= 0.95)`, `tool_error_rate = 0.0000 (<= 0.05)`, `p95_latency_ratio = 1.0005 (<= 1.3)`, `cost_ratio = 1.0000 (<= 2.0)`.
  - Check hỏng (1/5): `score_drop = 0.1833 (<= 0.02)` vì score tụt từ `73.3%` xuống `55.0%` khi tăng temperature lên `0.9`.
- INCONCLUSIVE khác FAIL thế nào, vì sao không được coi là PASS:
  - `FAIL` nghĩa là **đã đủ bằng chứng** (`n >= 15`, `judge_coverage >= 0.9`) và ít nhất một chỉ số chất lượng không đạt policy.
  - `INCONCLUSIVE` nghĩa là **chưa đủ bằng chứng** để kết luận chất lượng (thiếu mẫu, thiếu metric hoặc judge chưa chấm đủ). Nếu coi `INCONCLUSIVE` là `PASS` thì một bản lỗi chỉ cần chạy ít mẫu hoặc timeout judge là lọt qua gate lên production — nên `INCONCLUSIVE` bắt buộc phải chặn (exit code `2`) / tạm dừng (`paused`).
- Vì sao `score_drop` so với baseline:
  - Nếu chỉ đặt ngưỡng tuyệt đối (ví dụ `score >= 0.70`), một bản đang đạt `0.85` bị tụt xuống `0.72` (mất 13 điểm %) vẫn lọt qua. So sánh `baseline.score - candidate.score <= 0.02` giúp phát hiện mọi regression thực chất so với bản production hiện tại.

## 5. CP4 — Candidate và phát hành

- Bạn sửa gì trong `v2.yaml`, nhắm vào điểm yếu nào ở CP2:
  - Tạo `release/bundles/v2.yaml` (`sha256:093caaf6ba5437a4`, giữ nguyên `model: logix-mini`, hạ `temperature: 0.2 -> 0.1`): bổ sung định nghĩa rõ ràng cho từng mức `P1`, `P2`, `P3`, thêm quy tắc `escalate` (khi là `P1` hoặc khiếu nại hoàn tiền lớn) và 1 ví dụ minh họa để khắc phục điểm yếu `priority` (55.0%) ở CP2.
- Metric v1 → v2 (bảng):

| Metric                         | v1                      | v2                       |
| ------------------------------ | ----------------------- | ------------------------ |
| score                          | 73.3%                   | 91.7%                    |
| category / priority / escalate | 95.0% / 55.0% / 70.0%   | 100.0% / 85.0% / 90.0%   |
| p95 latency                    | 1082 ms                 | 1139 ms                  |
| cost / item                    | \$0.000064              | \$0.000083               |

- Đánh đổi cost/latency so với giới hạn trong policy:
  - Prompt dài hơn làm `p95_latency_ratio` tăng lên `1.0527` (+5.3%, giới hạn policy `<= 1.3`) và `cost_ratio` tăng lên `1.2969` (+29.7%, giới hạn policy `<= 2.0`). Cả hai đều nằm rất an toàn dưới ngưỡng policy, đổi lại `priority` tăng +30.0 điểm % (55.0% → 85.0%) và tổng `score` tăng +18.33 điểm %.
- Release `paused` (judge-timeout) và `promoted`: release id, đường dẫn evidence:
  - `paused`: `rel-c069f6f295` (`judge_coverage = 0.500 < 0.9`, `production` giữ nguyên `v1`) — evidence: `submission/reports/rel-c069f6f295-baseline.json`, `submission/reports/rel-c069f6f295-candidate.json`, `submission/reports/rel-c069f6f295-gate.json`.
  - `promoted`: `rel-12e6cf878d` (`PASS`, `production` chuyển sang `v2`) — evidence: `submission/reports/rel-12e6cf878d-baseline.json`, `submission/reports/rel-12e6cf878d-candidate.json`, `submission/reports/rel-12e6cf878d-gate.json`.
- Link PR có check `eval-gate` xanh:
- So sánh trace v1 và v2 trên cùng một ticket (trace id):
  - Ticket `T003`: ở `v1` (trace `0e13f540e7952726b50c038850b09f1a`), model trả về `priority: "P3"` (sai); ở `v2` (trace `341c376ed2c4ebdf2b36877b278a8618`), model trả về `priority: "P1"` (đúng).

## 6. CP5 — Báo cáo sự cố hotfix

- **Timeline** (giờ, sự kiện, release id): hotfix → gate chặn → override → phát hiện regression → rollback:
- **Thay đổi trong hotfix** (`diff` với v2):
- **Nguyên nhân gốc** và chuỗi bằng chứng: trường bị đổi → biểu hiện trong trace (≥ 2 trace id) → check gate hỏng (giá trị so với ngưỡng):
- **Nếu policy chỉ có ngưỡng tuyệt đối**, lỗi này có bị bắt không? (dẫn số):
- **Override:** reason, ticket. Override nên được kiểm soát thế nào:
- **Rollback:** lệnh, thời gian thực hiện, vì sao nhanh hơn rollback code:
- **Phòng ngừa:** bạn sẽ đổi gì trong policy/quy trình:
- Link PR có check `eval-gate` đỏ:

## 7. Bonus (bỏ trống nếu không làm)

- B1 — Canary: test bạn tự viết kiểm tra điều gì; vì sao hash ổn định theo session_id vẫn chưa đủ:
- B2 — Drift: PSI, mức cảnh báo, metric production trên dữ liệu cao điểm thay đổi thế nào, ngưỡng cảnh báo đề xuất:

## 8. Khó khăn và cách xử lý

- Lỗi đã gặp (log đã che key), nguyên nhân, cách xử lý:

## 9. Tự đánh giá

- Điểm tự chấm theo `RUBRIC.md` (C1–C6, bonus):
- Điều bạn học được nhiều nhất:

## 10. Tài liệu tham khảo

- Tài liệu đã dùng:
- Công cụ AI đã dùng, dùng cho phần nào:
