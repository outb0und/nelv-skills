# LinkedIn and multichannel in Nelv

Use the workspace's actual campaign controls. A workspace can have LinkedIn in the signed-in Nelv app while its MCP connection exposes only email creation and a combined inbox. Check tool schemas. Use channel-aware tools if exposed, or the authorized Nelv campaign editor when app control is available and permitted. Never use an email-only action for a LinkedIn operation. Do not copy session tokens, use private credentials or automate LinkedIn directly.

## Preflight

With the workspace environment loaded, the preview checks synchronized exclusions, account reviews and reservations. An unconfigured run reports history_unchecked. Recheck before any native enrollment. To simulate timing, include an optional steps array such as `[{"action":"invite","delay_days":0},{"action":"message","delay_days":1},{"action":"email","delay_days":3}]`. For each scenario supply connected, pending, accepted_day, reply_day or inmail_allowed on the row as applicable. A reply on day 2 should remove day 4 from the preview. This is a relative-day simulation. Compare it with the editor's actual time zone, limits and skip rules.

Check the workspace, access, draft-only flag, connected profiles, sender identity, local hours, allowed actions, daily capacity and any account needing attention. Use actual limits for the sender. Confirm the user's desired channel. An email-only campaign has no LinkedIn steps. A LinkedIn-only campaign can use a profile without a mailbox or a work email. A multichannel campaign uses one coordinated audience and both sets of senders.

Build a local preview with `python3 -B "$SKILL/scripts/channels.py" < audience.json`. Order people by priority within each buying unit. Include only authorized channels in available, including any permitted single-channel fallbacks. For a strict mixed campaign include only multichannel. Use real stable IDs. Set eligible true only after fit, ownership, previous outreach, open conversation and suppression checks. Keep uncertain identities on hold. Example input uses fictional records.

```json
{
  "channel": "multichannel",
  "available": ["linkedin", "email", "multichannel"],
  "include_catch_all": true,
  "rows": [
    {"id":"r1","account":"a1","person":"p1","eligible":true,"linkedin":"https://www.linkedin.com/in/example-one/","email":"a@example.org","tier":"valid"},
    {"id":"r2","account":"a2","person":"p2","eligible":true,"linkedin":"https://www.linkedin.com/in/example-two/","tier":"no_email"}
  ]
}
```

The example routes r1 to multichannel and r2 to LinkedIn. The helper keeps one primary contact per account, skips repeated profiles, emails and people, and retains email tiers. It cannot verify current connections or supersede Nelv's import preview. Use include_catch_all only when that matches the approved email policy. A held email does not invalidate a qualified LinkedIn profile. An opt-out or other block applies across the intended scope. Review profiles the helper cannot normalize.

## In the campaign editor

1. Open Campaigns → New campaign. Choose LinkedIn or Multichannel. Verify the workspace, channel and draft status again after creation. Reuse an existing appropriate draft on resume. Check current status before editing. Never change a live flow to a new channel as a shortcut.
2. Select the LinkedIn sender profile and its working hours. For a mixed campaign also specify the approved email senders. Use the reviewed Lead List selection or the supported profile import. Preview before import. Account for invalid URLs, blocked, duplicate, held and conflicting records. Recheck counts and identities if the preview changes. Confirm the same snapshot when prompted. A one-time list snapshot differs from explicitly following a monitor. Keep the latter off until separately approved.
3. For an eligible monitor use the native LinkedIn or mixed signal connection. Check its current state, audience filters and research setting. Verify the empty-source behavior, readiness, limits and ownership of future recipients. If new matches would enter before mandatory qualification, use a staging list. A direct email campaign link does not build a mixed flow.
4. Save the steps in the editor. When using a compatible integration, read the current revision, sender IDs, supported actions, branch restrictions and note limits. Preserve unrelated settings on edits. Preview real rendered examples at the longest field lengths. Never silently omit an approved invitation note when it will not fit.
5. For multichannel, save both sets of content and reload the combined flow. The order must contain each saved step once in sequence order within its channel. Each wait comes before the corresponding action. Preserve branch conditions. When exposed by the integration, submit the current source token and expected revision. Reload after any conflicting edit or unknown save result. Use the latest reviewed flow, never a cached revision.

## Decide based on what happened

- Already connected → skip the invitation and use the connected message.
- New profile → one invitation. After acceptance, send the useful artifact or specific question. A pending invite cannot receive a normal message. Wait or use an approved eligible email step.
- InMail → only if available, appropriate and budgeted. Use at most one. Check whether it was sent or skipped before any dependent action. Do not combine two initial pitches by default.
- Email unavailable → continue only along authorized profile paths. Profile unavailable → hold or use an approved email-only fallback. Record the path once.
- Reply, objection, booking or opt-out → halt pending touches on both channels and reconcile the native state. Read the actual thread and reply on its channel only after authorization.

Example LinkedIn sequence for a compatible editor, with copy to replace after verifying the evidence and preparing the offered work.

```json
[
  {"action":"invite","condition":"always","delay_days":0,"body":"","fallback_without_note":false},
  {"action":"message","condition":"connected","delay_days":1,"body":"I split the estates in the report into managed land and independent suppliers. Would that breakdown help with field planning?"}
]
```

For a mixed draft that has the two LinkedIn steps above and two saved email steps, this is one possible reviewed order. The delays are relative. Use the actual step numbers and current revision from the editor.

```json
[
  {"channel":"linkedin","step_number":1,"delay_days":0,"delay_hours":0},
  {"channel":"linkedin","step_number":2,"delay_days":1,"delay_hours":0},
  {"channel":"email","step_number":1,"delay_days":3,"delay_hours":0},
  {"channel":"email","step_number":2,"delay_days":5,"delay_hours":0,"requires":"previous_email_sent"}
]
```

If using a mixed flow, simulate connected, pending, accepted late, invalid email, missing profile, existing conversation and a reply just before a follow-up. Compare the next action and actual wait in the native preview. Do not assume every editor supports every condition.

## Start and reconcile

Show the reviewed draft, precise channel paths, eligible and held counts, sender profiles, copy, windows, limits and fallback behavior. After explicit launch approval only, start the standalone LinkedIn campaign with its own Start control or use the coordinated campaign's single Start control. Confirm actual status, current revision, next actions and first results. Never call an email activation tool for an unsupported channel. Respect draft-only access.

If the current connection lacks these controls, still return the deduplicated route file, sequence, sender requirements, import instructions and checks. Label the result prepared locally. Do not claim a draft exists in Nelv, or that outreach started, without readback. For LinkedIn threads use the Nelv conversation controls that support that channel. An email reply endpoint will reject them.
