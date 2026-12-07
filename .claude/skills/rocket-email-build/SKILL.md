---
name: rocket-email-build
description: Build, update and ship Rocket Loans HTML email templates in the Easy Email Templates repo from Figma designs. Use this whenever the user shares a figma.com link for an email, says "new emails", "build these emails", "here are the images for EMI 2", "swap the placeholders", "push/merge this email", or asks to fix spacing, headlines, icons or images in any template in this repo - even if they don't say "skill" or "template". Covers reading Figma, picking the sibling template to copy, placeholders vs reused hosted images, icon matching, render-checking desktop and mobile, and the branch -> PR -> merge flow.
---

# Rocket Loans email build

This repo is a set of standalone, table-based HTML emails sent through Salesforce Marketing
Cloud. Every email is built by hand from a Figma frame and reviewed side by side with its
siblings, so the job is less "generate HTML" and more "reproduce the design exactly, in the
house style, without surprising the reviewer". Read `README.md` at the repo root once per
session - it holds the build conventions and the client rendering gotchas (Outlook DPI guard,
painted cells, border-radius, `WNTL Display` never being declared). Everything below assumes it.

## 1. Read the design

Use the Figma MCP server. Parse the URL (`/design/<fileKey>/...?node-id=A-B` -> nodeId `A:B`),
call `create_session`, and load the `figma-design-to-code` guidance before `get_design_context`.

- `get_metadata` on the linked node first. A handoff page usually has one section per email
  (EM1, EM2, ...), each with a desktop frame (800 wide), a mobile frame (350 wide) and an
  "Inbox" frame holding the subject line (SL) and preheader (PH). Build every email on the page
  unless told otherwise.
- `get_design_context` on each desktop frame and on each mobile *content* frame (skip the
  footer - it is identical everywhere and bloats the output). Mobile type sizes, gaps and image
  crops differ from desktop, so never infer mobile from desktop.
- Image frames often stack several photo layers; the last child is the visible one.
- Watch for Figma leftovers and note them rather than copying them: component default icons on
  mobile, rows wider than their frame, copy that differs between desktop and mobile. Pick the
  sensible reading and record the choice (see section 6).

## 2. Start from the closest sibling

Don't write a shell from scratch. Find the most recent series that shares the same blocks and
copy its head, header, button, card and footer markup:

```bash
grep -l "Checking won&rsquo;t impact" */*.html     # red CTA with the credit-score check line
grep -il laurel */*.html                            # laurel row
grep -l "F0EED9\|F7F7F7" */*.html                   # olive / grey cards
```

The newest series' settings win (as of Dec 2026: `Holiday-2026-RLLD-and-RMSV/` and
`Pre-Application-Affiliate/`). That means `color-scheme: light` only, `[data-ogsc]` colour pins
only for live text over photos, `target="_blank"` on every link, outlined buttons drawn with a
`#767676` (or white-on-red) border over an explicit fill, VML `v:roundrect` behind every button,
and `{FNAME}` as the greeting merge field. The user calls this "the same email settings, like
dark mode" - match it rather than inventing new dark-mode CSS.

Each new Figma series goes in **its own new folder**. Ask for the file names if the user hasn't
given them (the last series used `EMI 1.html`, `EMI 2.html`, ...).

## 3. House rules that override Figma

These came from the user's reviews; each one fixed something they flagged.

- **Icons:** Figma 32px icon -> build at 40px; Figma 24px -> 30px. Exceptions: the lightbulb in
  In-Process "Heads up" cards stays 32px, and when a list card sits beside a fixed-height photo
  keep 32px so the card and photo bottoms line up (ask if unsure).
- **Rounded cards:** outer table with the colour + radius, an *unpainted* full-bleed `.card-pad`
  cell (32px 40px desktop, 32px mobile), then a painted inner table. Painting the full-bleed cell
  hides the radius in Gmail; leaving inner cells unpainted shows white in Outlook.
- **Forced line breaks:** when the design breaks a headline at a specific word, add
  `<br class="d-only">` (with a space before it) so the break holds in every font. Don't shrink
  the type to change the line count - the user wants the Figma lines.
- **Spacing after removed elements:** if the user asks to remove a divider, keep the space it
  occupied (e.g. 24 + 1 + 24 -> 48px) unless they say otherwise.
- **Check-line icons** (the 12px tick before "Checking won't impact your credit score") are
  top-aligned (`valign="top"`, 2px top padding) so they stay on the first line when it wraps.
- No cosmetic liberties: don't round things Figma doesn't round, don't restyle components.

## 4. Images: reuse first, placeholders second

Never export, crop or generate images. For every image slot:

1. **Search the repo for the same asset** (logo, stacked mobile logo, laurel rows, Trustpilot
   stars, single star, white check, EHL badge and many list icons are already hosted on
   `framerusercontent.com`). Compare by looking, not by name.
2. **Icons carry their card colour baked in** (#F7F7F7 grey, #F0EED9 olive, #F3EEE7 putty,
   #FFFFFF, #DE3341). An icon only matches if both the glyph *and* the background match the card
   it sits on. Use `scripts/check_images.py` to build a contact sheet of candidates and print each
   one's background colour.
3. Anything without a match becomes a placeholder at 2x of the display size, labelled so the
   user knows what to supply:
   `https://placehold.co/1504x518/E9E9E9/707070.png?text=EM1+hero+desktop+752x259`
   (icons: `https://placehold.co/80x80/F0EED9/707070.png?text=headset`).
   List every placeholder in the PR description and in your reply.

When the user later sends hosted URLs ("EMI 2 images: 1. hero desktop - ..."), run
`scripts/check_images.py <url> ...` first: confirm each file is exactly 2x its slot and that icon
backgrounds match the card. Then swap them in with `?width=W&height=H` (the 2x pixel size) and
no `scale-down-to` (it caps at 512px). If a supplied size doesn't fit the build (e.g. a photo
shorter than the card beside it), stop and ask how to reconcile it rather than stretching.

## 5. Check the render

Render every email at desktop and mobile widths and look at the screenshots next to the Figma
screenshot before handing over:

```bash
.claude/skills/rocket-email-build/scripts/render.sh "Pre-Application-Affiliate/EMI 1.html"
```

It writes `<name>-desktop.png` (800px) and `<name>-mobile.png` (350px, rendered inside an
iframe because headless Chrome won't size a window below ~500px) to a scratch folder and prints
the paths. Pass a width as the second argument to test narrow phones (e.g. 320) when text might
wrap. Fallback fonts are Arial, so line breaks can differ slightly from Figma; that's expected.

## 6. No header comment - document in the PR

Don't put a descriptive comment block at the top of the HTML (the team strips them; the
Pre-Application Affiliate emails have none). Only the functional conditional comments
(`<!--[if mso]>` etc.) belong in the file. Everything a reviewer needs - Figma file key and node
ids, SL and PH, deviations from Figma, which images are still placeholders - goes in the PR
description and in your report back to the user.

## 7. Ship: one branch and one PR per email

Ask before any `git push`; the user then usually says "push EMI 2" and later "merge".

1. `git switch main && git pull --ff-only`, then a branch named after the series and email
   (e.g. `pre-app-affiliate-emi2`). Check `git ls-remote --heads origin <branch>` first so you
   don't collide with a teammate's branch.
2. Commit only that email's file. The message says what the email is and lists the notable
   choices; end it with the attribution line from the session.
3. `gh pr create` with: the folder/file, Figma nodes, SL and PH, "What's in it", and
   "Deviations from Figma" / "Notes". End with the session's PR attribution line.
4. On "merge": wait for `gh pr view N --json mergeable,mergeStateStatus` to stop saying
   `UNKNOWN`, merge with `gh pr merge N --merge` (the repo uses merge commits), then switch back
   to `main` and pull.

Other emails in the series stay uncommitted until the user asks for them.

## Reporting back

Keep replies short and concrete: what was built or changed, what's still a placeholder (with the
exact sizes the user needs to export), any deviations from Figma, and what's committed vs local.
