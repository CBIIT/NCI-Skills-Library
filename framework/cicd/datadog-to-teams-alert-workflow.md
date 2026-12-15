# Datadog → Power Automate → Microsoft Teams Alert Skill

## Purpose
Generate a working configuration for routing Datadog monitor alerts into a Microsoft Teams
channel via a Power Automate flow, with automatic @mention of specific people based on a
Datadog alert tag (e.g. `@owner:jane.doe@company.com`, `@escalate:oncall@company.com`).

Use this skill whenever the user asks to:
- "send Datadog alerts to Teams"
- "mention someone in Teams when an alert fires"
- "build a Power Automate flow for Datadog notifications"

## Required inputs
Ask the user for exactly these two things if not already provided — this skill is designed
around a **static, user-supplied mention list**, not dynamic tag-based lookup:

1. **Teams destination** — Team name + Channel name (or a 1:1/group chat) where alerts should post.
2. **People to mention** — a list of Teams users to @mention on every alert. Accept either:
   - Full name (e.g. "Jane Doe") — usable in the flow's "Get @mention token for a user"
     action if your tenant allows name-based lookup, or
   - Teams User ID / UPN (email) — more reliable, works even with duplicate display names.
   Ask the user which they have on hand; UPN/email is preferred and should be recommended if
   they're unsure, since name-based resolution can fail when two people share a display name.

Optional follow-ups (only ask if the user's request implies they matter):
- **Severity routing** — should everyone always be mentioned, or only on certain severities
  (e.g. only mention people on Critical/P1, just post without mentions otherwise)?
- **Datadog site** — datadoghq.com, datadoghq.eu, us3/us5, ap1, ddog-gov.com, etc. (affects
  API/webhook URLs). Default to datadoghq.com if not specified.

This skill does NOT need a Datadog tag-parsing step, since the mention list is fixed and
supplied by the user up front rather than derived per-alert from monitor tags.

## Architecture
```
Datadog Monitor (any monitor tagged to use the alert webhook)
        │  fires alert, matches @webhook-teams-alert in monitor message
        ▼
Datadog Webhooks Integration (custom payload, JSON)
        │  HTTP POST
        ▼
Power Automate: "When an HTTP request is received" trigger
        │
        ├─▶ Parse JSON action (schema below)
        ├─▶ "Get @mention token for a user" ×N (one per person on the static mention list —
        │     no per-alert lookup needed, since the list is fixed at setup time)
        └─▶ "Post adaptive card in a chat or channel" (Teams connector)
                 → card body includes <at>Name</at> placeholders resolved
                   via the entities array (see Adaptive Card template)
```

## Step 1 — Datadog Webhook (custom payload)
Create this once under **Integrations → Webhooks → New**. Name it e.g. `teams-alert`.

- URL: the Power Automate "HTTP POST URL" generated after you save the trigger step (Step 2).
- Payload: use `$ALERT_TITLE`, `$ALERT_STATUS`, `$ALERT_PRIORITY`, `$ALERT_TRANSITION`,
  `$SNAPSHOT`, `$LINK`, `$TAGS`, `$AGGREG_KEY`, and any custom variables you've defined.
- Reference this webhook by name in the monitor's alert message, e.g. `@webhook-teams-alert`.

Custom payload template (JSON, `Encode as form` unchecked):

```json
{
  "alert_title": "$ALERT_TITLE",
  "alert_status": "$ALERT_STATUS",
  "priority": "$ALERT_PRIORITY",
  "transition": "$ALERT_TRANSITION",
  "alert_url": "$LINK",
  "snapshot_url": "$SNAPSHOT",
  "tags": "$TAGS",
  "aggreg_key": "$AGGREG_KEY"
}
```

No per-monitor custom variables are needed — the mention list lives in the Power Automate
flow itself (hardcoded or in a Compose action), not in the Datadog payload.

## Step 2 — Power Automate flow

### Trigger
`When a HTTP request is received` (Request connector). Leave the schema blank initially, send
one test payload from Datadog's "Test Webhook" button, then click "Use sample payload to
generate schema" — this guarantees the schema matches your real payload exactly.

### Action: Parse JSON
Use the Datadog payload as the content; the auto-generated schema from the trigger works here too.

### Action: Get @mention token for a user (one per person on the static list)
Teams connector action: `Get @mention token for a user`, added once for **each** person the
user specified — this is a fixed, small number of actions (not a loop), since the mention list
doesn't change per-alert.
- User (UPN/email, preferred) or display name: the value the user supplied.
- Each returns a token object with `.id` and `.displayName`, referenced by that action's own
  name in later expressions, e.g. `outputs('Get_@mention_token_for_a_user')`,
  `outputs('Get_@mention_token_for_a_user_2')`, etc. Rename each action (e.g.
  `Get_mention_Jane_Doe`) so the expressions stay readable when there are several people.

### Action: Post adaptive card in a chat or channel
Teams connector action: `Post card in a chat or channel`
- Post as: Flow bot (or a specific user if you have Teams Premium/approved app)
- Post in: Channel
- Team / Channel: as specified by the user
- Adaptive Card JSON: see template below, with one `entities` entry per mentioned person.

## Adaptive Card JSON template
Mentions in Adaptive Cards work via the `msteams.entities` block referencing a `<at>Name</at>`
placeholder in the text — NOT by pasting the raw email. Use each mention token's `.id` and
`.displayName` from its own "Get @mention token" action output. Below is the template for
**two** mentioned people (Jane Doe, John Smith) — add or remove one block per person to match
the user's list.

```json
{
  "type": "AdaptiveCard",
  "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
  "version": "1.4",
  "body": [
    {
      "type": "TextBlock",
      "text": "🚨 Datadog Alert: @{triggerBody()?['alert_title']}",
      "weight": "Bolder",
      "size": "Medium",
      "wrap": true,
      "color": "Attention"
    },
    {
      "type": "FactSet",
      "facts": [
        { "title": "Status", "value": "@{triggerBody()?['alert_status']}" },
        { "title": "Priority", "value": "@{triggerBody()?['priority']}" },
        { "title": "Transition", "value": "@{triggerBody()?['transition']}" }
      ]
    },
    {
      "type": "TextBlock",
      "text": "<at>@{outputs('Get_mention_Jane_Doe')?['body/mention/displayName']}</at> <at>@{outputs('Get_mention_John_Smith')?['body/mention/displayName']}</at> please review.",
      "wrap": true
    }
  ],
  "actions": [
    {
      "type": "Action.OpenUrl",
      "title": "View in Datadog",
      "url": "@{triggerBody()?['alert_url']}"
    }
  ],
  "msteams": {
    "entities": [
      {
        "type": "mention",
        "text": "<at>@{outputs('Get_mention_Jane_Doe')?['body/mention/displayName']}</at>",
        "mentioned": {
          "id": "@{outputs('Get_mention_Jane_Doe')?['body/mention/id']}",
          "name": "@{outputs('Get_mention_Jane_Doe')?['body/mention/displayName']}"
        }
      },
      {
        "type": "mention",
        "text": "<at>@{outputs('Get_mention_John_Smith')?['body/mention/displayName']}</at>",
        "mentioned": {
          "id": "@{outputs('Get_mention_John_Smith')?['body/mention/id']}",
          "name": "@{outputs('Get_mention_John_Smith')?['body/mention/displayName']}"
        }
      }
    ]
  }
}
```

Each mentioned person needs **both**: a `<at>...</at>` fragment in the visible `text`, and a
matching object in `msteams.entities`. The `text` value in each entity must match exactly
(including the `<at>` tags) the fragment used in the body, or Teams won't render it as a
real mention.

## Severity-based mention scaling (optional)
If the user wants mentions only on certain severities rather than every alert, add a
**Condition** after Parse JSON:
- If `priority` == `P1` or `alert_status` == `Critical` → use the full card (with entities/mentions).
- Else → use a plain-text "Post message in a chat or channel" action with no mentions.

Since the mention list itself is static, this only toggles *whether* the fixed people get
tagged — it doesn't change who they are.

## Common pitfalls (from field reports)
- Posting as "Flow bot" via `Post card in a chat or channel` works for @mentions; the older
  "Post an Adaptive Card as the Flow bot to a Teams user and wait for a response" action does
  **not** support channel mentions the same way — use the plain post action for one-way alerts.
- The trigger schema must be generated from a **real** Datadog test payload, not typed by hand —
  Datadog's field casing/nesting is easy to get subtly wrong.
- Datadog webhook timeout is 15 seconds with 5 retries on 5xx only — keep the Power Automate
  trigger response fast (respond 200 immediately, do heavy logic after) if you see duplicate posts.
- Name-based "Get @mention token" lookups can resolve to the wrong person if two people share a
  display name in the tenant — prefer UPN/email whenever the user has it.
- Every `<at>...</at>` fragment in the card body must have an exact-matching entry in
  `msteams.entities`, or the mention silently renders as plain text instead of a real tag.

## What the generator should output for a specific request
When invoked with concrete values (channel name, list of people with names or UPNs), produce:
1. The exact Datadog webhook payload JSON.
2. The exact Adaptive Card JSON, with one `<at>` fragment + one `entities` object per person
   the user listed, and action names matching a real Power Automate action per person.
3. A numbered setup checklist referencing actual action names to drag into Power Automate,
   including one "Get @mention token for a user" action per person, named for that person.
