---
name: job-signal-audit
description: Test whether job descriptions support an outbound offer. Measure title misses, paired keyword coverage and concentration by employer before treating listings as company intent.
---

# Find the work behind the title

Use public or authorized job exports, one dated snapshot at a time. Capture `employer,posting,title,body` as CSV. Use a stable employer key and retain a separate source map with URL, date and requisition ID if available. Strip HTML from body. For multiple boards at one company, namespace posting IDs by board. Count postings separately from vacancies.

Run from the skill directory, changing the example terms.

```
python3 scripts/scan.py jobs.csv "manual processes" "automation" --title "operations"
```

The report matches whole phrases with alphanumeric boundaries. It does not infer tools in use. Compare the joint count with the employer count and rerun excluding the largest contributor. Read at least one match and one near miss per segment when available. Check which lines recur verbatim on unrelated roles for the same employer.

Return a small evidence table with company, relevant task, subject, exact supporting excerpt, date, alternative reading, and action. Exclude prior experience, lists of interchangeable tools, company biographies, boilerplate and projects belonging to customers. Confirm who would own the work after the hire. A vacancy alone cannot establish purchasing intent.

For the strongest match, propose one concrete sample using fictional inputs. Explain how it tests a task the employer named. If asked, use Nelv to check company coverage separately. No permission to spend or send is implied.
