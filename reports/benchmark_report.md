# Báo cáo so sánh Single-Agent và Multi-Agent

## Luồng xử lý

Single-Agent Baseline:

```text
User Query -> Single Agent -> Final Answer
```

Multi-Agent Workflow:

```text
User Query -> Supervisor -> Researcher -> Analyst -> Writer -> Final Answer
```

Chi tiết vai trò trong multi-agent:

| Bước | Agent | Nhiệm vụ chính | Output |
|---:|---|---|---|
| 1 | Supervisor | Đọc trạng thái hiện tại và quyết định agent tiếp theo | `route_history` |
| 2 | Researcher | Thu thập nguồn và tạo ghi chú nghiên cứu | `sources`, `research_notes` |
| 3 | Analyst | Phân tích ý chính, trade-off, rủi ro và điểm yếu bằng chứng | `analysis_notes` |
| 4 | Writer | Tổng hợp câu trả lời cuối cùng có tham chiếu nguồn | `final_answer` |
| 5 | Supervisor | Kiểm tra đủ output và dừng workflow | `done` |

## So sánh kết quả

| Tiêu chí | Single-Agent Baseline | Multi-Agent Workflow |
|---|---|---|
| Luồng xử lý | Trả lời trực tiếp | Supervisor -> Researcher -> Analyst -> Writer -> Done |
| Nguồn tham khảo | Không có bước thu thập nguồn riêng | Thu thập 4 nguồn mock |
| Trạng thái trung gian | Ít thông tin để debug | Có `research_notes`, `analysis_notes`, `final_answer`, `trace` |
| Khả năng trace/debug | Thấp | Cao, từng bước route và từng agent đều được ghi lại |
| Cô lập lỗi | Thấp, một agent làm toàn bộ | Tốt hơn, mỗi agent có một trách nhiệm riêng |
| Latency/chi phí | Thấp hơn | Cao hơn vì chạy nhiều bước hơn |
| Trường hợp phù hợp | Câu hỏi ngắn, đơn giản | Tác vụ nghiên cứu cần nguồn, phân tích và handoff rõ ràng |

## So sánh chi phí

Trong chế độ mock, chi phí USD là `0` vì hệ thống không gọi API thật. Tuy nhiên có thể so sánh chi phí tương đối qua số lượt gọi LLM và token proxy:

| Thành phần | Single-Agent Baseline | Multi-Agent Workflow |
|---|---:|---:|
| Số lượt gọi LLM | 1 | 3 |
| Agent tạo output | Single Agent | Researcher, Analyst, Writer |
| Token proxy | Thấp hơn | Cao hơn do nhiều prompt và nhiều output trung gian |
| Chi phí mock | 0 USD | 0 USD |
| Chi phí OpenAI thật | Phụ thuộc model và token của 1 call | Phụ thuộc tổng token của 3 call |

Kết luận về chi phí: single-agent rẻ hơn cho câu hỏi đơn giản. Multi-agent tốn nhiều token hơn nhưng đổi lại có nguồn, ghi chú nghiên cứu, phân tích, trace và khả năng debug tốt hơn. Vì vậy multi-agent nên dùng khi chất lượng nghiên cứu và khả năng kiểm tra quan trọng hơn chi phí/latency.

## Kết luận nhanh

Single-agent baseline phù hợp khi câu hỏi ngắn, không cần kiểm chứng nguồn và không cần theo dõi nhiều bước xử lý. Cách này đơn giản, nhanh và dễ triển khai.

Multi-agent workflow phù hợp hơn với tác vụ nghiên cứu. Supervisor điều phối luồng chạy, Researcher thu thập nguồn, Analyst phân tích ý chính và rủi ro, Writer tổng hợp câu trả lời cuối cùng. Thiết kế này giúp người dùng nhìn rõ agent nào đã làm gì, dữ liệu trung gian ở đâu và lỗi xảy ra tại bước nào.

Route multi-agent quan sát được:

```text
researcher -> analyst -> writer -> done
```

Trạng thái cuối:

```text
sources: 4
research_notes: có
analysis_notes: có
final_answer: có
errors: []
```

## Failure Mode Và Cách Fix

Failure mode quan trọng nhất là dùng OpenAI API key không hợp lệ. Khi `OPENAI_API_KEY` được cấu hình nhưng key sai, OpenAI API trả về lỗi `401 invalid_api_key`, làm baseline hoặc multi-agent dừng trước khi sinh câu trả lời.

Cách fix là tách rõ chế độ demo và chế độ chạy thật. Project hỗ trợ `--provider mock` và `LLM_PROVIDER=mock` để demo local ổn định, không cần API key. Khi có key hợp lệ, có thể chuyển sang `--provider openai` hoặc `LLM_PROVIDER=openai` để kiểm thử lần cuối với OpenAI.

Các cơ chế giảm lỗi khác:

- Worker agent lỗi thì workflow ghi lỗi vào shared state thay vì crash im lặng.
- Search provider lỗi hoặc thiếu key thì `SearchClient` fallback về mock sources.
- `MAX_ITERATIONS` ngăn workflow bị lặp route vô hạn.
- Trace events giúp xác định agent nào đã chạy, chạy ở bước nào và trạng thái lúc đó ra sao.
