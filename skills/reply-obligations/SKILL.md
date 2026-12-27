---
name: reply-obligations
description: Review sales replies for outstanding promises, conditions and referrals. Reopen unanswered buyer requests and prepare draft responses for a rep to check.
---

# Who owes the next step?

Use a supplied transcript or a read-only copy of an authorized conversation. If using Nelv, retrieve the complete reply thread, including later corrections. Separate the current sender from quoted text and signature. Confirm time zone, latest turn and any opt-out or restriction before preparing a draft. Put restricted threads on hold and never draft around an objection to further contact.

For each live question, keep the exact short evidence, responsible party, next action, date in the buyer's words, timestamp and unresolved condition. If someone said yes, record what they agreed to. An introduction, a sample, a contract and a meeting are different commitments. A reference request is not permission to disclose customer information. Look up approved terms before quoting a price.

For multiple threads, label a local CSV `workspace,thread,request,event,order` with a stable request ID for each separate obligation. Order is an integer within each request. Events are buyer_question, seller_answer, automated, note, stop or incomplete. Label seller_answer only for a substantive answer to that request. Mark incomplete whenever history is uncertain. Run `python3 scripts/queue.py threads.csv`. This checks event ordering and human labels, not the meaning of free text. Bring broader account restrictions into the review separately.

Return a handoff sorted by overdue promises, unanswered questions and missing facts. Draft only the smallest useful response using confirmed information. Do not book, send, update a CRM or expose internal labels to a buyer on the basis of this review.
