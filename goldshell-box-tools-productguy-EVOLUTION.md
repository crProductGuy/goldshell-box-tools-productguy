# goldshell-box-tools-productguy: construction and evolution log

The record of how this project was defined, extended, and decided, session
by session: the owner's prompts (quoted or closely paraphrased), the
agent's questions, proposals and findings, and who decided what and why.
It is the source for `docs/how-this-project-evolved.md`, the essay, and it
is the file an agent reads with `STATUS.md` to pick the project up cold.
The rule for keeping it is in `AGENTS.md`.

The entries up to 2026-09-09 were reconstructed in one pass on 2026-09-09
from the local session transcripts, the git history, and the status docs,
after the fact. Entries after that date are written at the end of each
session. Nothing in this file is a credential, an address, or another
person's data.

Sessions covered by the reconstruction: A (09-05 morning to 09-06, the
diagnosis and the prototype), B (09-05 evening to 09-06 afternoon, plan
step 1), C (09-06 evening to 09-07, plan step 2), D (09-08 daytime, the
clock experiment by hand), E (09-08 evening to 09-09, clock trials, this
log, and the rule that requires it).

---

## Day 1, 2026-09-05: a tired miner and a diagnosis

**10:37, the owner.** "Investigate why the Goldshell SC BOX miner ... is running
a hashrate of only 30% of its nominal 900 GH/s." He pasted the stock UI's
numbers (avg 272 GH/s, fans 1200/1200, HW error 19 percent, 59.5 °C),
described the history (three good days, then a restart, then this), the
external fan he had added, and set the rules: the System page's Restart link
may be used no more than once in five minutes, "Think about this, give me a
plan for your research. Do nothing till I approve."

**10:39, Claude.** Read the machine notes, touched nothing, proposed a
working theory and a ranked list of causes: the fans at exactly 1200 are a
firmware floor, not a fan fault; the 19 percent HW error rate is the thing
to explain; candidates were power sag, failing chips or a voltage domain, a
hot spot the sensor cannot see, and a controller fault for the separate
"stops responding" symptom. Asked for the per-chip status data.

**11:17, the owner.** Supplied the web UI password and everything he had tried:
two PSUs at different voltages, two firmware versions, a pool change, the
temperature limit slider ("no effect on fan speed"), six to eight restarts
in three days. Noted the miner hashes faster with the external fan and
wondered whether it helps or hurts. "I approve phases 0 and 1. Ask me
anything, then go."

**11:25, Claude.** Findings from the miner's own logs and the hidden
per-chip data: the hashboard was in a re-initialization loop, "Read Nonce
Failed 10 Times, Reinit Device", resetting every nine seconds with ten
seconds of dead time each, 332 resets in the first hour, counted by a
`rebootcnt` the UI never shows. One chip, chip 8, produced 1460 of 1972
bad nonces while returning 34 good ones. Chips were running 75 to 94 °C,
not the 59 °C the UI reported, because the UI shows the board sensor.
Proposed a trial at 600 MHz through the manual power plan the stock UI
cannot reach, plus a logger.

**11:28, the owner.** "Go ahead with the 600 MHz trial ... I will be away about
an hour and a half." Set a token budget: "I don't want to spend more than
5000 tokens on that in total! Don't make a Fable-expensive polling loop!"
and the reason: keeping some hashrate going keeps his position on a pool
leaderboard.

**12:35, Claude.** One-hour result: board resets 332 to 0; hashrate from a
250 to 750 sawtooth to a steady 660 to 930; chip 8 from 34 good nonces per
hour to about 435; chip temperature from 75 to 94 °C down to 69 to 74.
Reading: chip 8 is marginal, not dead. At 725 MHz it fails timing and the
firmware resets the whole board; at 600 MHz it works.

**14:31, the owner.** "Leave it at 600, keep the watchdog running overnight."

**14:39, the owner.** "I don't see any of that data in the Miner page GUI! no
MHz, no strings, very basic." The gap between what the firmware knows and
what the stock UI shows became the project's reason to exist.

**14:44, the owner.** "bump up the fan speed to the highest you think safe ...
Leave me a one-line script to change clock and fan. Is there any way to
build a better web page with the data that's already there?"

**16:57, the owner.** "build the dashboard page, read-only status as you
recommend. We'll use it and probably add the controls later."

**17:33, the owner.** After seeing the first page: make it responsive (the
chart and the Miner box vanished at half a 24-inch monitor), add a time
scale with 5, 15 and 60 minute ticks, default fan 90 percent and show the
percentage.

**17:41, Claude.** Delivered all four plus a fan and temperature graph.
Found and reported that the fan field in the power plan is dead: the only
lever is the fan controller's target temperature on the board sensor.
Verified the history buffer's sample interval by timing it (2 samples in
112 seconds) before drawing the axis.

**17:50, the owner.** "good work on the responsive fixes! Looks OK even when
quite narrow!"

**17:56, the owner.** Pasted the browser console: the miner answering 401
sporadically. This became the "token check has a race" finding, the reason
every request in the toolkit is serialized and a 401 is retried before it is
believed.

**19:53, the owner.** "go ahead and try the tempcontrol flag experiment." (Ran
with sampling, an abort threshold and automatic restore; the flag does not
affect the fans.)

**20:24, the owner.** The turn that made it a product: "I'm going to want to put
a publishable version of this code into a public repo in my Crypto-focused
GitHub ... Other users of the SC BOX and maybe other Goldshell products can
find value in this. What license do you recommend for cypherpunks: MIT,
Apache, other? This is my gift to Bitcoin Mining with Goldshell Box series
machines. I also think I will want you to put (protected) buttons for
making changes, so people don't have to run scripts. I'm shooting for
near-normies who are somewhat technical ... Many will also be running this
on Linux ... Give me a tree of changes. We can build and test buttons first
before publishing."

**20:26, Claude.** The proposal: secrets and personal data out of the tree;
no hard-coded miner; the PowerShell/openssl encryption shell-out replaced by
about 120 lines of pure-Python AES-128-CBC so there are zero dependencies on
every OS; three processes become one `gbox serve`; model-agnostic display
with chip and board counts read from the miner; per-platform installers.
License: MIT, with the reasoning (Bitcoin Core's license, shortest, no
obligations on forks; GPLv3 rejected for a gift; Apache adds a patent grant
nothing here needs).

**20:26, the owner.** "I'd be OK giving users a pop-up to enter any needed creds
(as it does now) to avoid putting ANY secrets in a repo."

**20:26, Claude.** Agreed, then named the consequence: an unattended
watchdog with nothing stored sits idle after a reboot until someone types
the password again, "exactly when you want the watchdog awake" at 3 a.m.
Proposed the design that shipped: the dashboard is the only place a
password is typed; it hands the session token to the local service over
localhost, in memory only; the CLI prompts each time; `--remember` is an
explicit opt-in with the trade-off in the README; and the docs say outright
that this firmware's token is deterministic and never expires, so the
browser copy is password-equivalent, same as the stock UI.

**20:29, the owner.** "use your suggested repo name, and the page should work
standalone without the service." Two decisions in one line: the name
`goldshell-box-tools` and the standalone-page requirement that shaped the
credential flow and the CORS finding.

**20:42, the owner, session B.** Started the build from a brief with Goal,
Ground truth, Constraints and Done-when, ending "Restate the task before
acting." (This brief format, from the collaboration meta-prompt, opened
every build session after.)

**21:19, the owner.** On the first login modal: "unacceptably fiddly. You type
some stuff in the IP box and it starts emptying and overwriting. Typing the
password jumps up to the IP box again. FIx it." Six minutes later: "OK,
dashboard login worked and looks right on a quick look! Good rebuild!"

**21:26 to 21:28, the owner.** "Update the status doc and commit everything
green, then stop." Then "is the watchdog running for tonight, in case
anything bad happens?" Then "good, stop here for tonight." The checkpoint
prompt and the overnight question recur at the end of nearly every day.

## Day 2, 2026-09-06: the controller freezes, a security detour, and the push

**10:52, the owner.** "check now - mining pool thinks box is offline for a few
min."

**10:53, Claude.** The miner had been off the network since 10:12:34: no
HTTP, no ping, no ARP, while the rest of the LAN was fine. The watchdog had
correctly diagnosed "unreachable" and sent a soft restart three times; each
timed out because a frozen controller cannot take HTTP. Gave a three-step
checklist ending in a power cycle.

**11:12, the owner.** "power cycled it, check again. Was apparently hashing
before the power cycle, because it was pulling 190+ watts and throwing off
heat ... it's up now." (The manual 600 MHz plan survived the power cycle.
The hardware-watchdog gap, a smart plug on ping loss, went into the open
items and stayed there.)

**13:38, the owner.** "Run this curl command and save it in a security-notes
file about the Goldshell SC BOX family: ... disable WiFi. This should
prevent it from offering an open WiFi network of its own. Check that."

**13:40, Claude.** Could not scan for the network: since Windows 11 24H2 a
WLAN scan needs the Location privacy setting, a system setting it would not
change itself. Reported the evidence instead: the firmware object has no
access-point mode. Then raised something the owner had not asked about: the
miner held two WiFi networks and their password in plain text, readable
through the API, and recommended clearing them.

**13:52 to 14:09, the owner and Claude.** Four write shapes were accepted with
HTTP 200 and silently ignored while WiFi was disabled. Claude laid out two
options with a recommendation and a worst case. The owner: "Haha, those are not
my networks. Must have been un-erased from the previous owner of this
barn-find junky SC BOX." Then: "let's do the experiment. I want to know
this so I can share with others dealing with this flakey box product."
(Outcome: the firmware ignores the write in both states; `docs/security-notes.md`
records it. Claude also told the owner where the session transcript lives, who
can read it, and gave a one-line scrub for the credential that had passed
through it.)

**14:21, the owner.** "where are we on the plan to add this to my crProductGuy
github?"

**14:21, Claude.** "Not yet, by design," with each gate's status, then a
recommendation to wait for the buttons so the first public commit does what
the README promises, and the offer to push now if he preferred it off the
machine.

**14:24, the owner.** "I want to push now. Remind me the proposed repo name?"
Then: "1. created. 2. Protect email using the no-reply email. 3 is OK as
written. do it." (Squashed to one commit under the GitHub no-reply
identity, remote added, pushed; 0.1.0.)

**15:42, the owner, session A.** "Take STATUS.md out of the commit, then I'll
push the early release. I want to share it with someone who has HW issues
with a bad temp sensor making their BOX inoperable." the owner ran the push
himself from the prompt, hit the backslash-path error in Git Bash, fixed it
with forward slashes, pushed.

**21:40, the owner, session C.** The step 2 brief: four controls, confirm
showing the exact request, password re-entry for clock and restart, event
line on success, standalone and served.

**22:09, Claude.** Built and tested against the fake miner in a worktree,
"stops short of the real miner by design." Reported one deviation
explicitly: the revert-to-preset button also asks for the password, because
on this unit a preset means 725 MHz, the reset-loop clock. Sixty-six tests.

**22:11, the owner.** "1 and deploy, then restart the service and we will verify
together that the new dashboard is running."

**22:17, the owner.** Pasted the fan-target dialog's full request body: "shows
something scary: Info: powerplan 725." Two minutes later he pressed it:
"Done. The miner now reports plan 600 MHz ... fan target 66 °C ...
Observed: fans went up to full speed and loud." (The next morning's
follow-up made the dialog lead with a one-line diff per changed field and
fold the body under a toggle, and recorded the fan spike after any settings
write as expected behavior.)

**22:22 and 22:28, the owner.** "I'm going to bed now. Good work, see you in the
morning. watchdog is still running, right?" ... "save everything unsaved.
G'nite, mate."

## Day 3, 2026-09-07: what is safe to press, and the first step down

**11:08, the owner.** "check status this morning. Looks good to me from the
status page. Also think for a minute on what is safe for users to press on
the stock Miner page: are there SOME settings that are safe to 'Save', but
others not? Are we offering a replacement for those settings? Do we want to
make a 'replacement' Miner Settings page?"

**Claude.** Read the stock UI's page source rather than guess: the Miner
page's settings block has a fan-target slider and its Save handler always
writes `manual: false`, so nudging the slider silently returns the clock to
the factory preset. The rest of the stock UI writes to its own endpoints and
is safe. Proposed a per-page safety table for the README instead of a
replacement settings page, and an order of work. **11:19, the owner:** "I agree,
use your order."

**22:24, the owner.** "done at 575." Claude verified the change from the service
side: event line, plan, clock, zero resets, hashing through the change, the
fan spike. **22:26, the owner:** "I want to run it slower overnight tonight and
see if errors decrease on the bad chip 8. I set it to 500." This is the
first move of the clock experiment, and it was the owner's idea.

## Day 4, 2026-09-08: the experiment, by hand

**08:20, Claude, session D.** Caught up from STATUS.md, offered the
morning check; **the owner:** "yes, run it." (`scripts/chip-rates.py` was
written that morning: bad-nonce share of one chip per clock segment from the
log, with the rule "compare the bad share, not the count, because a slower
clock attempts fewer nonces.")

**09:30, the owner.** "I've changed the clock up to 550 MHz to test error rate
there. I want to optimize clean nonce rate = max output of valid shares for
mining." The goal changed here, from "stop the reset loop" to "find the
most productive clock." "We will watch for 2 hours, then change again ...
yes, set it up as a loop!"

**09:31, Claude.** Before scheduling: a cloud schedule cannot reach the
miner or this PC's log, so it would fire every two hours and fail; session-
only was the right fit. **The owner:** "session only for both reminder and
action."

**10:15, Claude.** First comparison table (600, 500, 550) and an anomaly
flagged rather than hidden: one 600 MHz segment computed at 1521 shares per
hour, 2.4 times the others, cause unknown, "treat that one as suspect."

**11:05, Claude.** At 575 MHz for 39 minutes: chip 8 showed its first bad
share since the clock came down, 1.69 percent, six nonces. "Could be
noise; worth letting it run longer." Asked whether the owner wanted to keep
watching or step back.

**13:20, the owner.** "Note cooler temps on sensor and chips around 13.00 EDT
after I put the external fan pulling on the outlet side of the miner box.
Box fan speeds dropped more than the temp. Do a quick error rate check."
(Board sensor down 2.4 °C, internal fans from 1860 to 1200 RPM and stayed
there. Airflow buys more fan speed than the fan target does.)

**Through the afternoon.** The two-hour check ran five times. Each report
was a table with the same columns; by 20:15, 575 MHz had held clean for
nearly ten hours at 0.10 percent bad share with the same six bad nonces.
"I don't have anything to flag; still your call on whether to keep running
the comparison at 575 MHz or step up toward 590 to 600 MHz."

**20:08, the owner.** "push now to GitHub to make the buttons public."

**20:13, the owner.** "tell me about these errors above: PreToolUse:Edit hook
error ... command not found." Claude traced it to a backslash path being
launched through Git Bash, which strips the backslashes; every edit for a
day had silently skipped its snapshot. **20:19, the owner:** "yes, fix the hook
slash issue."

## Day 4 evening to Day 5, 2026-09-08 to 09-09: turning the method into a feature

**20:49, the owner, session E.** With a screenshot of the previous session's
table: "I want to take the lessons from the logging in the last session I
just exited, and build error log counting and tabular display into the app.
Purpose: make it clear to others how to use the clock and fan speed
buttons, particularly clock slow-downs, to reduce errors from marginal
chips like we did ... Go into plan mode. I propose adding a table near the
bottom of the status page ... clock rate, duration, worst-chip bad share
percentage, bad shares/hour, board resets, HW error rate %, and accepted
shares/hour ... Give me a proposal for this, and draft user instructions for
how to run the controls and background data collection to allow the user to
systematically or even in a series of multi-hour trials, sequence through a
set of clock rates manually or automatically."

**Claude, plan mode.** Before writing the plan, ran a throwaway script over
the real log to ground the column definitions, and found two things that
changed the design. The 1521 per hour "outlier" had the same hashrate as
the 643 per hour segment: it was a different pool session, and pool
difficulty sets shares per hour, so accepted shares per hour is not a
throughput number and the table needed a hashrate column. And every counter
resets on a controller restart, so a run must break where uptime drops. The
plan added four log columns (all-chip nonce totals, fan target, overheat
flag) so HW error rate and fan setting come from the log rather than the
firmware's running average, an in-place migration of the existing log with
a backup, a segmenter, a dashboard table with a rollup per clock and fan
target and a toggle for individual runs, `gbox trials` for the terminal,
and `gbox trials run` for unattended stepping with abort rules. It listed
six decisions with the reasoning, the largest being that the runner is a
CLI process, not a service thread, so the service never gains a
clock-changing endpoint. It included a full draft of the user guide. The owner
approved the plan as written.

**Build.** Test-first throughout: 101 tests by the end. Verified in Chrome
against a scratch service running on a copy of the real log, which also
exercised the migration for real. A short trial against the fake miner ran
end to end. The security review of the branch found nothing. Merged,
service restarted 21:28, the real log migrated with a backup; the first
real sample confirmed that the firmware's Hardware Errors counter equals
the chips' bad-nonce sum.

**21:46, the owner.** "run the runner against the real miner."

**Claude.** Asked one question with a recommendation: which clock list, and
whether to run it in a visible console window (so Ctrl-C applies the end
clock) or in the background. **The owner** chose the recommendation: 600 MHz for
6 hours, end at 575, visible window.

**21:50, the owner.** Reported an error line from the window and a preference:
<!-- gstyle-ignore-start -->
"BTW I have been using PowerShell, not Windows PowerShell ... Note that you
should avoid powershell.exe and instead use pwsh.exe on this machine and
any other Windows machines of mine."
<!-- gstyle-ignore-end --> The error was Claude's own quoting
mistake in the launch command; the preference went into a memory and, at
The owner's request, into the machine notes file every agent reads.

**22:23.** The guard tripped as designed at the first check past 30
minutes: chip 8 at 8.5 percent bad share at 600 MHz, clock set back to 575,
exit code 2. Two days of the first observation reproduced in 34 minutes.
The first 29 minutes back at 575 showed 2.9 percent, which looked alarming;
by morning it was 0.11 percent over twelve hours. "Errors lag a clock
change" became a documented reading tip.

**2026-09-09, 10:55, the owner.** "Miner is warm but not hot, wall plug power
draw is a very steady 183W per a Kill a Watt in-line power meter (vs. 223W
when it was originally running at full stock speed) and very bouncy from
71 to 230 when the unit was resetting constantly. So 575 MHz is a nice
power-saver too, for those with expensive electricity ... This may be
useful to others." Then: "at 725 MHz stock frequency, I observed around
920 GH/s when I first ran the unit before it went unstable." The power
table in the guide followed, with the per-watt efficiency worked out (4.1
versus 4.0 GH/s per watt: efficiency barely moves, absolute spend drops 18
percent, and the miner hashes at all).

**16:19, the owner.** "Have you saved all the important learnings here into
docs?" Answer: mostly; four findings were only in the gitignored
STATUS.md. They went into `firmware-api.md` (a Counters section) and the
guide.

**17:07, the owner.** "review the plan, let me know if there are any
inconsistencies or things I might want to include." Seven inconsistencies
found, including one of Claude's own (a "v0.2" mention with the version
still 0.1.0), and six additions suggested. **17:15, the owner:** "bump to
0.2.0, tag both, and update the plan with the suggested additions," plus
the idea for this document and for documenting the stock UI's hidden debug
page, "because most users won't know about it, and you've gotten excellent
info there."

---

## Patterns worth drawing out in the narrative

- **The owner set the rules of engagement first, every time.** Restart at most
  once in five minutes; do nothing till approved; a token budget; the real
  unit only with the owner pressing the buttons; ask before acting. The
  collaboration got faster as those rules held, not slower.
- **The gap between what the hardware knows and what the vendor shows** was
  the product insight, and the owner saw it in one line: "I don't see any of that
  data in the Miner page GUI!"
- **Claude's most useful contributions were findings, not code:** the
  reset loop and the one chip behind it; the dead fan field; the token race;
  the Save-button trap read from the vendor's page source; the plaintext
  WiFi credentials nobody asked about; vardiff making shares per hour a bad
  metric; errors lagging a clock change.
- **The owner's most useful contributions were the questions that changed
  scope:** "is there any way to build a better web page"; "what license for
  cypherpunks"; "what is safe for users to press"; "I want to optimize clean
  nonce rate"; "build the lessons into the app"; the wall-power reading no
  log could see.
- **Disagreement was cheap and used.** Claude recommended waiting to push
  until the buttons existed; the owner pushed anyway to help a specific person,
  and was right to. Claude declined to change a Windows privacy setting and
  proposed the evidence instead. The owner pushed back on the fiddly login
  modal, the scary dialog body, the wrong PowerShell.
- **State lived in files, not in the session.** Every day ended with
  "update the status doc, commit everything green, then stop," and every
  build session started from a four-line brief. Five sessions, no lost
  work, one two-day trial reproduced in 34 minutes by the tool that trial
  produced.

## What stays out of this file

Session transcripts are private and stay with the owner. Credentials and
addresses that passed through them during the work are not in this file,
the repo, or the docs, and the log is read for that before every push.

---

## 2026-09-09, session E continued: the log becomes a rule

**Goal, in the owner's words.** "bump to 0.2.0, tag both, and update the plan
with the suggested additions" ... "document the debug page(s) in an
easy-to-find part of the repo, because most users won't know about it" ...
"I am also interested in creating a 'how this project evolved' ... Can you
reconstruct prompts and your questions and ideas?" Then: "OK to add the
long-form essay in the crProductGuy repo, written in neutral voice" and
"I'd like to require adding a 'project construction and evolution log' as
a formal tracking artifact to be created as we go, for anything I build
with Claude or other agents and harnesses."

**Questions asked and answered.** Where the log lives and what it is
called: at the project root as `<project-dir-name>-EVOLUTION.md` (the owner's
pick of the recommended option). Committed or local: committed, public by
default, with a rule against credentials and other people's data. Which
repos push to GitHub: this one only.

**Decisions and reasoning.** The runner stays a CLI process (unchanged).
Version 0.2.0 because the log format, CLI surface, and HTTP API all changed.
A per-project `AGENTS.md` for this repo, public, so the constraints
(one request in flight, append-only log columns, no settings proxy in the
service) survive being read outside the owner's working root.

**Built.** `v0.1.0` and `v0.2.0` tags; `docs/plan.md` brought up to date
(decisions table, layout, deferred items); `docs/stock-ui-debug-page.md`;
this log, reconstructed from five transcripts; `AGENTS.md` and `CLAUDE.md`
in the repo; the rule itself in the owner's root instructions and project
templates (outside this repo).

**Findings.** A "v0.2" mention had shipped with the version still 0.1.0
(the agent's own inconsistency, caught in the plan review). The
reconstruction surfaced that a credential typed into a prompt on day one
sat in a local transcript; it was redacted and a pattern-based scrub left
for the transcript of the session that quoted it.

**Pushback.** Claude asked whether linking the crypto GitHub identity to a
portfolio narrative was intended before writing the essay into the public
repo; the owner confirmed it was.

**Left out.** The essay is written after this entry; the meta-prompt repo
The owner proposed in the same turn is a separate project and gets its own
log.

## 2026-09-09, late evening: the rename, the second freeze, and a word banned

**Goal, in the owner's words.** "rename it to goldshell-box-tools-productguy,
do all of it." Earlier the same evening: "get rid of that damned AI-speak
'honest'. I NEVER say that, and neither should you, because it implies that
the speaker is shading the truth other times." And: "Keep the
preset-picker password."

**Decisions and reasoning.** The name: the owner first proposed a `pg-` prefix
for "Product Guy"; Claude recommended against it because `pg` reads as
PostgreSQL to most developers and offered `productguy-` as prefix or
`-productguy` as suffix; the owner chose the suffix. The package name and the
`gbox` command stay as they were. "Honest" and its relatives ("honestly",
"candidly", "frankly", "unvarnished", and kin) are now a rule in the owner's private
anti-patterns file and a failing check in the public agent-style-guide;
five occurrences were removed from this repo's docs, two of them
pre-dating this session. The preset picker keeps its password prompt:
every clock change asks, no exception for the most dangerous one.

**Built.** The rename on GitHub (the owner, in the browser, as the repo owner);
remote URL, README, AGENTS.md, plan, essay, homepage URL, and this file's
name updated. The local directory rename is deferred to the next session,
because this session's shells held the directory open and Windows refused
the rename; the Startup launcher was briefly pointed at the new path, left
the service down for a few minutes, and was reverted.

**Finding.** During that few minutes the log showed the miner had been off
the network since 19:00, the second frozen-controller episode after
2026-09-06: six watchdog restarts timed out, the daily cap was hit at
20:29, no ping, no ARP. The owner power-cycled it at about 21:50. His wall
meter read 53 W while it was hung, against 183 W hashing, with barely warm
air: the hashboard idle, only the controller alive. That number is now in
`firmware-api.md`, and the plan's deferred-items table records that the
trigger for a hardware watchdog has fired.

**Pushback.** On the prefix, above. And when the owner asked whether Claude
could switch the browser's GitHub account for him: no, because that is his
sign-in; he did it himself.

## 2026-09-09 night to 09-10, session F: the power-cycle module, researched and proposed

**Goal, in the owner's words.** "go into research mode, then planning mode
overnight. I want to add an optional module to this tool to allow
auto-power-cycle of a hung miner. I have TPlink Kasa brand smart switches
around here, including an HS-105 ... already inline with this miner power
plug ... 1) Estimate the market share % of the top 5 wifi-controllable
consumer smart plugs ... 2) check for any other repos that I overlooked.
3) quick action: scan that HS-105 ... It has an energy sensing readout in
it ... 4) go into planning mode, devise a plan for adding this feature,
with effort estimate including making it windows, Mac, and Linux-friendly
... Give me a secondary recommendation for a smart plug brand or set of
models to support, including home PDU modules." The trigger was the
second controller freeze, the evening before: a soft restart cannot reach
a frozen controller, and only a power cycle clears it.

**How the session ran.** Unattended, so every question was written into
the proposal with the assumed answer instead of asked. Three research
agents ran in parallel with search budgets and a stop rule; the plug
probe ran in the main session, read-only by decision, since the miner was
believed to hang off that plug. The test suite was run once at the start.

**Findings that changed the design.** The plug named as inline with the
miner reported its relay off while the miner hashed, so it was not the
miner's plug; LAN discovery found a second Kasa plug with an energy meter
reading a steady 188 W, matching the wall meter. The HS-105 has no energy
meter on any hardware version, contrary to the brief. Two consequences
went straight into the design: an `init` command that records the plug's
device id and refuses to cycle any other device, and a `discover` command,
because the owner's own recollection of which plug was where was wrong.
Four minutes into the trace the miner froze for the third time, 34
minutes after the previous power cycle, and the metering plug's reading
fell from 188 W to 38 W in the same minute: the identity question was
answered by the failure the module is meant to fix. The session did not
cycle the plug (not authorized, and the push notification to the owner could
not be delivered); the plan records the open decision. The plan came back
approved with no word from the owner, read as the harness's auto mode rather
than the owner, so nothing was built until he spoke.

**23:27, the owner.** "recheck miner, I think it's hashing now, 183W ... I
don't think it needs a power cycle. confirm." Confirmed: the miner had
come back at 23:13 with the plug's relay closed the whole time, the first
self-recovery in three freezes. **23:30, the owner:** "I didn't touch the
power or the machine, so maybe it did self-recover. I like the 15 min
power cycle if apparently dead. What do you need from me to build to the
plan?" Three questions, three answers: build tonight unattended in a
worktree and stop before merge; commit the proposal with the plug names
removed; one security pass at feature-complete.

**Built, 23:35 to 00:05, test-first throughout.** Phase 1: the driver,
discovery, the fake plug, the config block, the four `gbox power`
commands. Phase 2: the watchdog rung, the watts column, the health block,
the page's service line and marker, the wiring in `gbox serve`, the
guide, README, plan, security and firmware notes, version 0.3.0. From 101
tests to 165 plus 21 in JavaScript. Two mistakes caught by the tests and
worth recording: a config block assigned directly skipped the defaults
merge (fixed by making it a property), and a test that used the default
service port reached the live service and wrote one stray line into the
real event log (fixed by pointing test configs at a dead port). The
security pass found nothing above threshold and suggested cleaning plug
names before they reach a log or a terminal, since anyone on the LAN can
rename a legacy Kasa plug; built and tested. A scratch walk-through with
the fake miner and fake plug showed the dry run writing "would cycle"
after the second failed soft restart and, armed, cycling the fake relay
and counting one cycle on the page. Nothing merged, nothing restarted,
nothing pushed: the branch waits for the owner.

**Decision taken without the owner, flagged for him.** A second cycle after a
settle gap needs the whole ladder again (two fresh failed soft restarts),
the more conservative reading of the plan, rather than firing at the
first judgment after the gap. **Morning of 2026-09-10, the owner:** "I agree
with your call." He also had the stray test line deleted from the live
event log. The night was clean: 12.7 hours at 575 MHz, 19 bad nonces of
128,705, chip 8 off the weak list.

**Noon, the owner.** Asked what comes next and whether to provoke a real
plug cycle, run up the clock, or build more. Recommended: merge and
deploy; one deliberate cycle; a watchdog-provoked cycle by pointing a
second service instance at a dead address (the only on-demand test of
the judgment path against real hardware, one power cycle); no clock
increase, since nothing ties the freezes to clock and a higher clock
only reproduces chip 8's known failure; then watts per clock in the
trials table, the Linux installer, the Shelly and Tasmota drivers, the
case study, KLAP last. The owner: "Do 1-4 now ... I authorize you to
power-cycle the Kasa when you get to that. I accept your recommendation
on not running up the clock." Asked whether to compact or restart the
session first; the answer was restart, per the session-hygiene rules
(14 hours, several gates), with the brief written into `STATUS.md`. The
session ended there; the merge and the cycles belong to the next one.

**Research.** No public source gives brand-level smart plug share;
estimates were given as ranges with the basis stated, TP-Link plausibly
first. Home Assistant's install counts put Shelly nearly two to one ahead
of Kasa among local-control users, which set Shelly as the second driver.
Fourteen repos were inventoried; none is usable as a dependency (standard
library rule, and the reference one is GPL), and none is needed: the
legacy protocol is about sixty lines. The newer KLAP protocol needs an
AES decrypt the repo lacks and account credentials, and no device on this
LAN speaks it.

**Proposed.** The cycle as the next rung of the existing watchdog ladder:
unreachable, two soft restarts failed, fifteen minutes, plug answers with
the right identity and reports on, under the daily cap. Dry run by
default, so the log proves the judgment before the relay moves. No
dashboard button, keeping the service free of state-changing endpoints.
Watts as an appended log column, evidence rather than a gate. Effort about
one and a half sessions for the feature, half more for Shelly and
Tasmota, one for KLAP that cannot be verified here.

**Left out.** Any write to either plug; SNMP, Matter, Meross and Wemo;
the directory rename from the previous checkpoint, which needs a session
started outside the directory.

## 2026-09-10 midday, session G: 0.3.0 deployed, the plug proven twice

**Goal, in the owner's words** (from the brief he approved at noon, carried
in `STATUS.md`): "deploy the power-cycle module and prove it on the real
plug, in four steps": merge and release 0.3.0, record the plug, one
deliberate cycle with the miner hashing, one cycle provoked through the
watchdog, then leave the live service armed. "I authorize you to
power-cycle the Kasa when you get to that. I accept your recommendation
on not running up the clock." The session was told to restate the task
before acting, and did: goal, context, constraints, done-when.

**Deploy.** The branch's 165 tests were run once more before the merge
and passed. `main` fast-forwarded, the previous session's log entry
committed, `v0.3.0` tagged and pushed. The service restarted from the
Startup launcher and reported 0.3.0; it widened the log to 22 columns.
One small mismatch surfaced there: the event line says a copy was kept
as `log.csv.bak`, but the migration deliberately never overwrites an
older backup, so the `.bak` on disk is still the 21-column copy from
09-08. Design, not fault; the wording is looser than the code.

**Recording the plug.** Discovery listed the same two plugs as the night
before: the HS105 with its relay off and the HS110 reading 187 W with the
miner hashing at about 183 W on the wall meter. `gbox power init` refused
a piped "y" ("no terminal to confirm on: pass --yes") and was rerun with
`--yes`; the guard did what it was built for and the flag is the
intended unattended path. Dry run first, one more restart, status
showed the plug and 187 W in the new column.

**The deliberate cycle.** `gbox power cycle` needs a terminal and the
typed word CYCLE, and Git Bash's winpty refuses piped input, so the
agent could not confirm it programmatically. Rather than work around the
guard, it opened a visible PowerShell 7 window at the prompt and waited;
The owner saw the window ("I saw this modal over this terminal") and typed
the word. 12:11:07: relay open 15 s, then closed. The meter went 187 W,
39 W, 38 W, 190 W on the 30 s polls; the miner answered a timeout, then
an HTTP 500 while booting, then a good sample 66 seconds after the cut,
at 575 MHz manual with zero board resets. Sixty-six seconds is faster
than the two to three minutes the guide promises, and under the
watchdog's two-minute unreachable threshold, so the live watchdog never
stirred. The live config was then armed and the service restarted;
status reads ARMED.

**The provoked cycle.** The only on-demand test of the judgment path
against real hardware: a second instance on a scratch data directory,
its config a copy of the live one with the miner address changed to a
LAN address that answers neither ping nor ARP, port 8767, power armed.
`--remember` from the brief was dropped as unnecessary, since the copied
config already carries the stored password. A Monitor watched its event
log and a detached 40-minute stop-loss stood ready to kill it, because
after the settle gap the ladder would run again and cycle a second time.
The ladder ran as designed and on the
clock the guide predicts: login timeouts from the first poll, the first
failed soft restart at 12:18:27, the second at 12:32:58 after the
ten-minute gap, and at 12:33:13, with the episode 17 minutes old, `power:
cycled #1 today: off 15 s, on (miner unreachable for 2 min; 187 W
before)`. The scratch instance was killed 30 seconds later, then the
stop-loss timer. The live service, which had no part in the decision,
recorded the outage from the other side: a timed-out poll with the plug
at 39 W, an HTTP 500 while the controller booted, and a good sample at
12:34:12, 60 seconds after the cut, at 575 MHz with zero board resets and
189 W. Its own watchdog never reached the two-minute threshold, so the
live event log carries only the deliberate cycle; the provoked one lives
in the scratch instance's event log, copied into the data directory as
`provoke-2026-09-10/`. Two power cycles, both authorized, both survived
at the manual clock.

**Decisions taken without the owner, flagged.** Using `--yes` on `init` after
the piped answer was refused (the identity condition in the brief held:
the plug whose meter fell to 34 W during the freeze). Opening a window
for the CYCLE word instead of bypassing the guard. Omitting `--remember`.

**Left for later.** The worktree removal, the directory rename and the
transcript scrub still need a session started outside the directory. The
event-line wording about the `.bak` copy. The trials table's watts
column and GH/s per watt are next in the accepted build order.

## 2026-09-09 23:18 to 2026-09-10 16:40, session H: a screenshot read, a wrong guess corrected, the freeze pinned down

**The goal, the owner, 23:18.** "check the miner. Report looks funny. Fans full
but doesn't seem to be hashing. maybe needs a soft reset?" Then a PDF of
the dashboard at 23:15, two minutes after the third freeze ended.

**Read from the service, not the miner.** The log showed accepted shares
climbing, 700 GH/s, fans already falling from 4440 to 3840 RPM: a fresh
boot, not a fault. Answer: no soft restart; it would only wipe the
firmware's history buffer again and send the fans back to full.

**A wrong guess, corrected.** The agent said "something power-cycled it
at 23:13", inferred from the 42 s uptime. Session F, running at the same
time, had the plug's meter and knew the relay never opened: the first
self-recovery in three freezes. Restated to the owner the next day.

**The screenshot explained.** Empty hashrate graph: the miner's 288-slot
buffer is wiped by a boot and had one sample, and a one-point path draws
nothing (open item). Fans at 90 percent: how the fan daemon starts. Chip
8 "failing" at 4 bad of 69: noise in the first minutes, under 1 percent
within the hour every time.

**The owner, 16:30:** "have you saved this history ... and the service log
perf table?" No: the raw rows were in the service's files, the read-out
was only in the session. Pinned the window (last good row 22:21:53 with
nothing abnormal in it, unreachable 51 min), pasted `gbox trials` verbatim
into STATUS.md, and at the owner's word copied STATUS.md beside his
miner-status PDFs in OneDrive. Nothing on the miner or the service touched.

## 2026-09-10 16:19 to 17:40, session I: the scrub, the rename, and what was holding the door

**The goal, the owner, 16:19.** "pick up goldshell project, read status.md, do
the directory rename (goldshell... to goldshell...-productguy, I believe -
check the notes). scrub the transcript. What are next steps after that?"
Two chores that three sessions had deferred, each because it had started
inside the directory it was meant to rename.

**The scrub ran first** and found the password ten more times in the
2026-09-08/09 transcript, in three encodings; all replaced. The script's
directory list was widened so a later run reaches transcripts of sessions
started from the parent folder or from the renamed checkout.

**The rename failed twice more**, "being used by another process", with
the service stopped and this session's shells parked outside the
directory. Rather than kill by guesswork, the agent wrote a short
PowerShell script that reads every process's working directory from its
process block, since no Sysinternals tooling is installed here. It named
the holders: two idle Claude Code sessions from earlier days, the console
the 09-08 clock trial had run in, three orphaned `tail -F` monitors left
behind by earlier Monitor calls, two Explorer windows, and two leftovers
of session G's own tests. The lesson, now in the machine notes: Windows
will not rename a directory while any process has it as its working
directory, and idle agent sessions and file-manager windows count.

**Pushback from the harness, and a question.** The auto-mode classifier
refused to end the two Claude sessions, and earlier the worktree removal.
The agent stopped and asked; the owner closed every stale session and window
himself. The Explorer windows were navigated away instead of closed. While
the question stood, the service was relaunched from the old path so the
miner was not left unwatched.

**Then the routine part:** rename, launcher path, relaunch, health check,
`git worktree repair` for the merged worktree the classifier would not
let go, memory copied to the new project path, notes updated, export
re-run, 165 tests green from the new location.

**The owner, 19:16: "check out the 6-minute visible gap in the fan speed and
2 temp traces on the graphs, from 16:22 - 16.28."** With a screenshot.
The log settled it: the gap is the service stopped for the rename attempt
(last row 16:23:46, `service: started` at 16:28:55, every row on either
side `ok`), and a second, shorter one at 17:27 to 17:29 for the rename
itself. The hashrate chart above has no hole because it comes from the
miner's own buffer. The agent noted that the chart cannot tell a service
outage from a miner outage and offered a marker at each service start;
The owner: "yes, please. add that!"

**Built (0.3.0, web files only, no restart):** `service: started` lines
now join the marker set on the fan chart, drawn as S, hover for the line;
other `service:` lines still do not. The caption gained a one-line legend
for the four glyphs. Test-first: the marker test was rewritten to expect
the S and to keep excluding the token line, failed, then passed; 21 JS
and 165 Python tests green. Checked in Chrome against the fake miner on a
scratch service: a dashed line at the start time with the right hover
text. Two things learned on the way: the browser had cached last night's
`app.js` for that port, so a hard reload was needed, and the page only
redraws markers on its 60-second service tick, so a check inside the
first minute shows nothing. Merged fast-forward; the live dashboard
serves the new file at once.

**The owner, 21:5x: "Push what you can. I don't understand what Housekeeping
Item 1 is."** Pushed. The item was the merged power-cycle worktree still
sitting in the project folder; explained as a leftover copy of the code
whose branch was already in `main`, and removed at his word. Then: "do
the two wording fixes and the one-point chart."

**Three small fixes, test-first, one worktree (`0e208e5`).** The
migration event line had claimed "copy kept as log.csv.bak" every time,
while the code deliberately never overwrites an older backup; now
`migrate_columns` returns whichever note is true ("copy kept" or "the
older log.csv.bak was left as is") and the service writes that. The
cycle command had promised two to three minutes to boot; the SC-BOX was
measured at 60 to 66 seconds twice, so it now says about a minute and
allows two or three on other units, with the guide's example matching.
The hashrate chart, handed a buffer with one sample after a boot, drew
an axis and nothing else; the buffer handling moved into a small tested
helper and one sample now yields a sentence saying what the number is
and that the graph starts at the next sample. Each test was written to
fail first, and did. 22 JS and 166 Python tests green. The one-sample
note was seen in Chrome by pointing the fake miner at a fixture copy
whose buffer holds a single value. No service restart: nothing running
in the service changed behavior before its next start.

**Left for later.** The glyph hiding under the series label when the
event is recent, and the accepted build order, unchanged: watts and GH/s
per watt in the trials table next.

## 2026-09-10 late to 2026-09-12 11:45, session J: 0.4.0 planned, expanded, built and released; the power rung proves itself overnight

**The goal, the owner, 2026-09-10 late evening.** "Go into planning mode and
make a proposal 1) adding Watts and GH/s per watt in the Trials table, 2)
for adding a graph line for watts along the same timescale ... in a new
graph section below Fan and Temp, with a note that it's from supported
TPLink Kasa devices ... 3) a box for current wattage at the top, after
Shares and Clock." Then, the next day: "Add to the rolling log at the
bottom: interventions that this software made ... Add right-hand '% of
Max' axes on the graphs where the max can be known ... In the future, I
want to generalize this to Goldshell SC Lite models ... Advise and ask me
if there are any reasons to split this work."

**Questions and answers.** Rows logged before the plug show "?" (no
manual Kill A Watt table). The Power tile is always shown. 0.4.0 with a
tag, because two endpoints gain fields. The finder he had in mind was
find.goldshell.com, which had failed to show his own running unit. No
other Goldshell hardware here or coming; owners of other models test the
drafts. Fan percent is RPM over the model's maximum RPM, not the
firmware's duty cycle, because reading the duty cycle every poll would
add a few-hundred-KB fetch to each cycle. The interventions table
includes his own actions. Split as advised: 0.4.0 now, other models as
0.5.0 with its own plan.

**Research that shaped the plan.** The other developer's repository for
the SC Lite uses the same web API family (same login handshake, same
settings endpoint), which means the login and settings code carries over
unchanged; what differs is per-board data from a cgminer endpoint that
returns 500 on the BOX, a debug page that can be locked, a power-plan
string with a millivolt and a trailing term, and a fixed 85 °C fan
target. Goldshell's finder is an account-based listing, not a LAN scan.
The SC-BOX and SC-BOX II spec pages would not render to a fetch; their
figures come from retailer listings that agree, and the model table says
so per row. The plan file records all of it with sources.

**Built, test-first, one worktree per step.** A regression from the
previous session came first: the hashrate hover read a variable the
one-sample fix had removed; fixed alone, merged, live. Then the trials
columns (a segment's watts is the mean over the rows that have a reading,
with its own count, because the plug can miss a poll; a rollup weights by
that count; GH/s per watt always in GH/s), a model table in both
languages with a test that keeps them identical, the health endpoint
gaining the miner's model, its rated figures and the plug's name, the
page's log-row parser made null-safe for watts (a blank cell is a hole,
never zero), the interventions parser with its join to the samples for
"miner back after N s", the shared panel scaffold with a right-hand
percent axis, the watts section with the verified Kasa list and
TP-Link's link, and the Power tile. 175 Python and 26 JS tests. Verified
in Chrome against the fake miner and fake plug; one screenshot showed
the axis title clipping, fixed. The security pass found nothing; its one
note, a non-string model value crashing the health handler, was fixed
with a test. Tagged v0.4.0, pushed, one service restart.

**What the log had been doing while the plan was written.** The
acceptance test the previous checkpoint named ran three times overnight:
freezes at 23:43, 05:40 and 06:25, each followed by two failed soft
restarts and a power cycle, each cycle bringing the miner back in about
a minute. A fourth freeze at 10:25 met the daily cap of three cycles and
the miner stayed hung. Four freezes in eleven hours against three in the
week before: a change in the unit, worth watching. **A gap found on the
restart:** the caps are in-memory counters, so the 0.4.0 restart handed
the watchdog three fresh cycles on a still-hung miner. Within what the owner
armed, and the ladder will most likely recover the unit, but a restart
should not reset a safety cap; reading the counts back from the event
log at start is the fix, recorded as the next item.

**What happened next (watched live).** Soft restarts timed out at
11:31:42 and 11:46:14, the plug cycled at 11:46:29, and the first good
sample came at 11:47:30: 575 MHz, 189 W, 61 seconds after the cut. Four
automatic recoveries in twelve hours, every one within about a minute.
The owner: "write all this to notes if not already." Done: STATUS.md carries
the timeline, the cap gap with its fix and a brief, and the watch on the
unit's freeze rate as his call.

**Left for later.** The cap persistence, first. The 0.5.0 plan for other
models. Event-log rotation. The glyph under the series label.

## 2026-09-12 afternoon, session K: a PSU swap logged, the caps made to survive a restart, the clock under "now", the version in the header

**The owner's brief.** First: "pick up goldshell project, read status.md,
stop." Then, by hand, a manual change to log: the 360 W fanless power
brick (about 11.8 V DC out) replaced by a Bitmain APW3++ 1600 W, on at
14:45, 12.18 V DC to the miner under load at 575 MHz, the in-line meter
reading 180 W, 184 VA, 0.98 PF, 1.5 A at 119.2 V. Then: "let's roll on
next planned SW improvements," plus two page asks: the time under "now"
in the hashrate graph ("it's kind of hard to notice the most recent
update time in the upper right") and the software version somewhere easy
to see, the header line being fine. Then the caps: "Make sure that the
daily cap is high enough to accommodate these controller-going-AWOL
events that are now more frequent. Uptime of hashrate is more important
to me than capping interventions. I'd be OK with 8 power-control restarts
a day if needed. Keep smacking it so it runs."

**The swap, and a flag withdrawn.** The event was posted through the
service's own event endpoint so it lands in the interventions table as
"you"; the 200-character cap on a posted line cut the first attempt in
the middle of the meter readings, so those went in a second line (twice
this session; a warning or continuation lines is a small item for
later). The plug's meter read 55 W while the miner hashed, which the
agent flagged as the miner no longer being on the HS110. The owner: "I think
the measurement you flagged was transient as the system was powering up."
The log said otherwise on both counts: not a plug mismatch (197 W steady
from 14:56:39, matching the Kill-a-Watt and the owner's app), and not the
power-on either. Two hashboard resets at 14:55:39 and 14:56:39, ten
minutes after power-on, with chips back to 31 C and the firmware
reporting 50 MHz for one sample. The owner: "I wasn't touching anything at
14:55, those resets count." They are the first resets at 575 MHz since
the clock trials ended; the brick ran zero for days. The draw at 575 MHz
was 181 to 183 W before them and 196 to 198 W after, a step, not a ramp;
the brick had given 187 to 193 W the same morning. Core voltage is not
visible through the firmware API, so the cause is a guess, recorded as
one. Observation period: about a day, reset count against the brick's
zero, at about 10 W more at the wall.

**Design, bounded, approved in one round.** Three items in one 0.4.1:
the caps read back from the event log at start (the gap found in session
J), the wall-clock time under "now" on every chart (the owner: "all charts"),
and the page's own version in the header after firmware and uptime.
The owner declined a security pass ("no security pass"); the agent had
already said the only new input is the service's own event log.

**A finding that changed the caps.** Reading the ladder before raising
the cycle cap: a cycle needs two failed soft restarts, and `check()`
takes a restart slot before the PUT goes out, so every cycle costs two
of the watchdog's own `max_restarts_per_day`. With the live values (6
restarts, 3 cycles) the restart cap would have stopped the ladder one
rung short of an 8-cycle day without a word in the log. So: the config
now refuses a restart cap under twice the cycle cap, the default restart
cap goes from 6 to 12 so the defaults do not block their own third
cycle, and the owner's config went to 20 restarts and 8 cycles.

**Built and verified.** Test-first: six watchdog tests (recent lines
only, failed attempts count as they do live, hand cycles never, garbage
ignored, the newest seeded restart or cycle holds its settle gap, and
the done-when: three seeded cycles refuse a fourth and log the cap
line), three config tests, two JS tests, one Python test that keeps the
page's `VERSION` equal to `gbox.__version__`. 185 Python tests green (the
JS suite runs inside them). In Chrome on a scratch service against the
fake miner with a hand-written events log: the service wrote "watchdog
picked up 1 restart and 3 cycles from the last 24 h of the event log;
the daily caps carry on", health showed `cycles_today` 3, the header
read "fw 2.2.5 · up 10 h 27 min · gbox 0.4.1", and "16:58" then "16:59"
sat under "now" on the hashrate and the fan and temperature charts.
Merged fast-forward, tagged `v0.4.1`, the live service restarted at
17:00:43: it picked up 9 restarts and 4 cycles, the same numbers a grep
of the last 24 hours of the log gives. Live headroom at that moment: 4
cycles and 11 restarts before the caps, and the overnight lines start
rolling off the window at 23:45.

**Left for later.** Not pushed (the owner pushes). The ladder's timing was
not touched: with `after_minutes` 15 a freeze costs about 17 minutes of
hashing before the plug moves, and the owner's "uptime over interventions"
argues for shortening it; recommended, not done, since he asked for
caps. The event-line cap warning. Then the 0.5.0 plan, the Linux
installer, the other plug drivers.

**Addendum, 17:05 to 17:30: 0.4.2.** the owner: "0.4.1 is very good," then
four asks. The service log reversed, newest first, "like Interventions
... easier to see relevant things in a limited window." The ladder
defaults cut ("I like your recommendation ... like 5 minutes") with the
values shown on the page "to make it obvious how to configure them":
`min_gap_minutes` 10 to 5 and `after_minutes` 15 to 5, so the plug moves
about 7 minutes into a freeze instead of 17; the Service section now
carries a "Ladder:" sentence built from a new `ladder` block in the
health endpoint, ending with the config file's path and "restart the
service after editing." The posted-event cap raised ("anything up to
500 chars"): 500, the top of his range, since the cap only bounds abuse
and the page is loopback-only by default. And a proposal, not code, for
the tiles whose "since start" and "since page opened" leave a viewer
unable to tell what the numbers mean; given in chat for his pick.
Test-first again: two server tests, two JS tests, the config test
re-pinned. 187 tests green. Verified in Chrome on the scratch service.
Merged, tagged `v0.4.2`, live at 17:24:29 with the same seed line (9
restarts, 4 cycles). One judgment call flagged in STATUS: additive
health fields shipped as a patch version, not a minor.

**Addendum, 17:30 to 18:10: 0.4.3, the tiles; the checker fixed upstream.**
The owner picked two hashrate tiles over one and said build it. The rule that
came out of the proposal: every number names its window with a clock
time the viewer can see. The header shows "up 10 h 27 min since 07:33";
the average tile is "Hashrate since boot 07:33" with the last hour's
mean from the miner's own buffer under it (so it works as a file too);
HW error rate and board resets read "since boot 07:33 · N in the last
hour" from the service log, the hour being sums of row-to-row increments
so a boot's counter reset never shows as a negative; opened as a file
with no log they say "since 18:00 (page opened)" instead of the old
"since page opened" with no time. Three JS tests, one existing row-shape
test extended. 187 Python and 33 JS tests green; Chrome on the scratch
service. Merged, tagged `v0.4.3`, live at 18:01.

The three style-checker failures in this log were false positives, and
The owner asked for the checker fixed rather than the text: `is_quoted` only
looked at the match's own line, so a quotation wrapped across lines (a
log quoting what someone typed) flagged its words. The fix in
agent-style-guide (`a31792b`, pushed) also checks the enclosing
paragraph for a quotation spanning lines, capped at 800 characters; two
tests. The one remaining hit, the entry that lists the banned words
while describing the rule, now quotes each word so the checker reads a
mention as a mention. This file: 0 fail, 35 warn.

**Close of session K, 19:50.** the owner: "push the goldshell commits." Pushed:
`origin/main` at `8851d4e` with the three tags. The rest of the evening
went to work outside this repo (the Mac-to-Windows SSH star and the
style checker), recorded in the working root's notes rather than here.
Left for the next session: watch the APW3++ reset count against the
brick's zero; the first freeze on the 5-minute ladder is the test of the
new timings; then the 0.5.0 plan for other models, the Linux installer,
the other plug drivers, event-log rotation.

## 2026-09-12 evening to late night, session L: the 0.5.0 plan redirected into holds and planned power, then built unattended

**The owner's brief.** "load the goldshell project", then "start executing 2:
0.5.0 plan. Any questions?" The 0.5.0 plan on file was the other-models
work. The first framing question (cut it into one release or two) never
got its answer, because the owner's next message redirected the whole session:
"since manual power cycling by me or some user causes loss of the board
reset counter, what can we do to preserve that? Is there any reason to
want to put a 'cycle power now' button on the UI? ... The question behind
the question is how to keep that while enabling low-operator-friction hard
power off / on as part of normal daily operations, not just recovery from
'hung'."

**Findings that set the design.** The reset counter is not lost by a cycle:
the service logs it every poll, the trials table sums per-segment
increments, and the 0.4.3 hour tile sums row-to-row increments; only the
firmware's own "since boot" figure drops to zero. The missing piece was
different: a planned outage looks exactly like a freeze to the watchdog
(two minutes unreachable, two failed restarts, the plug cycled about
twelve minutes in, which would turn a deliberately-off miner back on), and
a cycle by the wall switch was invisible to the log. The argument for a
button was not convenience but that every power event should pass through
the one place that records it as the owner's and tells the watchdog.

**Questions and answers.** Daily operation by hand or on a schedule: "c",
both, schedule second. The owner then raised the shutdown case himself: "a need
for a 'shut down now' button that informs the software of an impending
power-down ... so we don't want to have the service reacting to an
unreachable device that's unreachable for physical reasons." That became
the hold, with the buttons and the schedule as three ways into one state.
How a hold ends: the agent recommended explicit release or expiry; the owner
chose the miner's own return ("B. Less user planning and cognitive load
... I'd rather the SW detect that the miner is up"), and floated a
20-minute expiry. The agent argued that under auto-release the expiry only
covers an abandoned outage, so shorter is not safer, and proposed one hour
default with 20 min and 4 h on offer; the owner: "Looks good, build it! See you
in the AM."

**Decisions.** The password rule: Off and Cycle prove the miner's password
by a login through the service (someone who can prove it can already set
725 MHz), On and Hold need none. Plug Off is a hold with no expiry, safe
because the rung already refuses to cycle an open relay. Two good samples
release a hold, a guess to be calibrated. Version 0.5.0 takes this; the
other-models work moves to 0.6.0. Spec: `docs/power-hold-proposal.md`.

**Built, test-first, in a worktree, unattended:** the hold on the watchdog
(seeded from the event log like the caps); `Miner.verify_password_hex`;
`gbox/power.py` with `PowerControl` (off, on, cycle in a thread) and
`Scheduler` (edges only); three POST routes and the health fields; the
page's Power block, dialog path and hold banner, with the interventions
parser reading the new lines; `gbox hold`, `gbox power off`, `gbox power
on`; the `schedule` block validated at load and ticked by the poller.
Every step: failing test, then code. Suites at the docs step: 260 Python
and 39 JS green.

**Left for the morning, on purpose.** The live service was not restarted
and `main` was not touched: the watchdog was the thing recovering the
miner overnight (five freezes that day) and new watchdog code should not
take that duty over while nobody is watching. Deploy is a `--ff-only`
merge, the tag, and one restart. Then the live done-when with the owner's
hands: Hold 20 min and Release, Off then On on the real miner, the log
lines and a reset tally that does not drop.

**Addendum, 2026-09-13 afternoon: deployed.** the owner, after a morning of
data: a freeze at 06:46 and the plug's cycle at 07:00, after which chip 8
threw about 1,040 bad nonces and the board reset 34 times in the first 35
minutes at 575 MHz, then ran normally for seven hours. His reading was
"Chip 8 is failing slowly"; the log's reading was one bad cold start
against six normal ones that week and no upward trend in the steady-state
rate, with the next cold start at 550 MHz as the test. He had already set
550 MHz at 14:20. He asked for the record to be completed (a pool-port
change and its correction, posted as event lines), then: "deploy 0.5.0
now, merge and restart the service." Fast-forward merge, tag `v0.5.0`,
worktree removed, one restart at 15:33; the start line reads 0.5.0 and
the caps carried over. The live done-when with his hands is still open.
Also found from the same log: the ladder's second soft restart lands about
10 minutes after the first, not 5, because judging needs a full fresh
window after the gap; a fix was proposed, not built.

**Addendum, 2026-09-13 late afternoon: 0.5.1, release means hashing.**
The live done-when, the owner's hands: Hold 20 min (logged, auto-released),
Off with the password (logged, relay open), On. "The unit is acting
weird: low wattage, both red LEDs on, not hashing. I think it needs
another power cycle. What do you see from the LAN?" The log: controller
up and answering, clock 0, chip temps 0, board sensor -150, fans winding
down, 9 W at the wall: the hashboard never came up after the power-on.
The hold had released on two HTTP answers. Five minutes later the older
stall rule (accepted frozen) sent a soft restart and the board came back
with it, at 550 MHz. The owner: "fix the release rule so it needs hashing."
Test first (a boardless controller answering with a zero hashrate must
not release; the poller must pass the signal), then the rule: the poller
passes `hashing` (a nonzero 20 s hashrate), only hashing samples count.
Wording changed everywhere from "answers" to "hashes". Patch version
0.5.1. A second finding from the same afternoon: "board absent after a
power-on" is curable by a soft restart, and the stall rule finds it in
five minutes.

**Addendum, 2026-09-13 evening: the Linux installer (plan step 3), and
the 0.6.0 charts agreed.** the owner, after the syslog read: "I think we need
another new graph box, showing the avg error rate per unit time, and the
error rate per worst chip per unit time, vs. the clock rate ... a longer
time horizon - probably 3 days ... Argue with me or ask questions." The
agent argued for bad share over bad count (a faster clock attempts more
nonces), for board resets on the same chart (the 16:02 event was 46
resets and 9 bad nonces; an error chart alone stays flat through it),
for time on x with the clock overlaid, 30-minute buckets, and one
appended all-chips column written board-aware; the owner took all of it, added
"the other graphs should be extended to a min of 24 hours", asked about
polling on a multi-board unit (answer: no change; the per-chip data is in
the request the poller already makes), chose to build this separately
from the other-models work, and said the purpose plainly: "for the human
operator to see when things really went bad on a graph, so she/he can do
something." That is 0.6.0, spec to follow.

First, at his word, the Linux installer for a friend: "I really want to
get the Linux version out tonight." No WSL or Docker on this box, so the
live checklist runs on the Ubuntu 22.04 sibling after a push. Built
test-first: a dry-run test under bash asserts the unit and the command
sequence; the script mirrors the Windows launcher (same command line,
same data rule, uninstall), adds linger with a sudo fallback message, and
refuses non-systemd boxes with a pointer. 0.5.2. Devuan, which the owner may
use for a node: no systemd; the answer would be a respawn line in
/etc/inittab or a runit service directory, and the installer could grow
that as a second backend once there is a box to test it on.

## 2026-09-13 evening, session M: 0.6.0, the operator's view over days

**The owner's brief.** "Spec looks right, write the plan and build it," on
`docs/charts-proposal.md`, itself the product of an argument he asked
for: bad share over bad count, resets on the same chart, time on x, 30-minute
buckets, every chip logged every poll, all other charts to 24 hours. His
purpose, kept at the top of the spec: "for the human operator to see when
things really went bad on a graph, so she/he can do something."

**Built, test-first, in a worktree, in order.** (1) The `chips` column:
every chip's cumulative counts as `board.chip:good/bad`, from the icinfo
request the poller already makes, so a bigger unit costs disk, not
controller time; three older tests that said "watts is the last column"
were updated to the new width. (2) `gbox/series.py`: every row read, the
window cut into buckets aligned to midnight, means over good samples,
counts as row-to-row increments with the counter-reset rule the tiles and
the trials table already use, the worst chip per bucket from the chips
column with the flagged-chips column as the fallback for older rows,
events in the window. One test expectation was corrected mid-way: an
increment belongs to the bucket of the later sample, as the spec says.
(3) `/api/series?hours&bucket`, cached by the log's modification time
and size; three days compute in a third of a second and answer from cache
in two milliseconds. (4) `gbox errors`, which read the live log at once
and showed the morning: chip 8 at 55% with 34 resets in the 07:00 bucket,
46 resets on a flat share at 16:00. (5) The page: the panel renderer
gained long-span ticks with dates at midnight, step lines and bars; the
hashrate, fan, temperature and watts charts draw 24 hours of 5-minute
means when served; the errors section draws three days of bad share,
worst chip, clock and resets with the counts on hover; `/api/log.csv`
gained a `tail` parameter so the tiles stop pulling the whole log. (6)
Docs and 0.6.0. Verified: 42 JS tests, the Python suite by a fresh agent
into an evidence file, and Chrome on a scratch service fed by a new
synthetic three-day log generator (`tests/make_synthetic_log.py`): the
burst, the hole, the clock step, the markers, the day labels, the
tooltip; the standalone file unchanged.

**Left out, said so.** Log rotation goes with the multi-board work
(0.7.0); alerting later; a clock-on-x scatter only if the time chart
leaves the owner wanting it. One slip to own: the series module's tests were
written before the code but ran green on their first run, so there was no
red run for that task.

**Addendum, 2026-09-13 evening: the charts after the owner's first look, and a
design review.** the owner, on the live 0.6.0 page: bold the axis titles;
tooltips truncate at the right edge, "they should grow left"; Power at
the wall above the three-day chart so the 24-hour charts sit together;
and the resets panel was "too touchy": hovering should read resets from
anywhere in that panel, with "some slight visual break between the 3
sections" and the hovered one emphasized. Built and merged as web-only
changes (no restart): axis titles bold, tooltips flip left, section order,
panel separators, the hovered panel lifted with its own tooltip. Then
"Run Claude Design to see if there are any other visual improvements":
a canvas with three directions for the errors chart drawn in the page's
own tokens, each with its motivation and tradeoff. A second look at the
artboards caught two false claims in one option's note and a crowded
marker pair, fixed before the owner saw it. The owner: "I accept Main": alarm
bands on bad half hours, a three-fact strip, worded markers, the clock
as a block. Built the same evening; the first live look found the clock
fill closing across log gaps into a wedge and the watchdog's own restarts
burying the owner's actions among the worded markers; both fixed. The owner
also asked for explainers on Hold and Release "plain to the user or
accessible to the user easily"; proposed on the canvas as a "what is
this?" disclosure under every control plus a Terms section, his pick
pending.

**Addendum, 2026-09-13, 20:15: 0.6.1.** the owner, with a screenshot: "a
numeric bug (maybe from bad data from the controller, but nonsensical
negative temps." It was the controller: with the hashboard absent at
15:46 the firmware reports the board sensor as -150 and the chip as 0,
and a five-minute mean of those rows read -131. The series now treats
that as no reading and the line breaks instead. Same message: "the text
on the display page is too soft; too 'gray' as opposed to black. I have
mediocre eyes with some cataracts, so I think the density should be
increased by 50%," and the legend letters and triangle made bold. Done:
darker secondary and muted text in both color schemes, chart text 12px,
bold marker glyphs. And "I like what I see and the proposal": the
explainers went in as proposed, a "what is this?" disclosure under every
control with the Hold and Release wording from the canvas, title
tooltips on the power buttons, and a Terms section. Patch version 0.6.1,
one restart. Verified on the live page.

## 2026-09-13 late evening, session N: 0.6.2, the ladder's second rung on time

The owner: "pick up goldshell project", and from the next-actions list "1 and
4": the ladder timing and the housekeeping (a picker; confirmed which
numbering he meant before touching anything). The item on record said
the second soft restart landed about 10 min after the first, not 5. Read
from the code and the 09-12 18:16 freeze (attempts at 18:17:59 and
18:27:30, cycle at 18:27:46): after a restart every rule waited for the
5-minute gap and then a full 10-sample stall window of fresh samples
before the 2-minute unreachable rule got a look, so the plug reached a
frozen controller at about 12 min where `power-cycle.md` promised 7. Two
readings of the fix were put to the owner: the 2-minute window strictly after
the gap (about 9 min, as STATUS had worded it) or a window that may reach
back into the gap (7 min, the documented intent; same evidence, two
minutes sooner). The owner: 7. Built test-first in a worktree: the unreachable
rule reads its own window once the gap has ended; the stall rule still
needs a full window after the gap. Two further decisions made and flagged
rather than asked: once two restarts have failed, `after_minutes` is
checked on every dark sample (an `after_minutes` longer than unreachable
plus the gap used to wait a whole extra gap for the next restart's turn),
and a rung refused once in an episode is not asked again until that turn
(self-review caught the plug being queried every 30 s for the rest of an
outage). Found on the way: the old power-rung tests still read as if
`after_minutes` were 15 and passed only because the slow ladder overshot;
they now say their timings. 46 watchdog tests, 320 Python green with the
JS inside; fast-forward merge, tag v0.6.2, service restarted 20:58:59 and
`/api/health` answering 0.6.2. Not pushed (the owner's call). Not yet seen on
a real freeze. Housekeeping: the stale brief at the bottom of STATUS.md,
still describing 0.3.0 and plan step 3 as next, replaced by a pointer to
the top; the ladder-timing item retired. Chip 8 checked from the log:
clean at 550 MHz since 16:30. Left for later: the Ubuntu installer check
(needs the sibling machine), 0.7.0.

## 2026-09-13 night, session O (unattended): the capture request and 0.7.0 gate 1, the model seam

The owner: "pick up the goldshell project, find the next thing in status.md."
The list's first three items were watching (the first freeze on 0.6.2,
chip 8, the Ubuntu installer check, which needs the sibling machine); the
next buildable item was 0.7.0. The session proposed splitting Part C of
the 2026-09-12 plan into three gates (the model seam and plan dialects;
per-board sampling with `boards.csv` and per-board panels; `gbox discover`
and log rotation) and said out loud that all of it is built against
another lab's notes, not a unit. The owner: "what would I need to tell a dev
with an SC Lite about what to capture for Devs and Minerinfo, and how to
capture it? Write an MD file about that ... Go ahead and start with Gate 1
overnight. I'm off to bed."

**The capture request** (`docs/capture-request.md`, committed on main):
seven read-only requests, one at a time with a pause (the token race and
the burst crash), for bash and PowerShell 7; the token from the stock
UI's browser storage or from the encrypt one-liner; pools, wifisetting
and the syslogs deliberately left out; the MAC in `setting.name` replaced
before sending; the debug-lock 401 and the Bearer-or-bare header as
findings to report. Written so the owner can forward it as is.

**Gate 1, built test-first in a worktree, not merged:** the model table
grew a capability profile per row (plan dialect, per-board source,
whether `/dbg/` answers, fan target, what the temperature target is) and
`profile_for` gives an unknown model the SC-BOX's path with every
optional capability off; `/api/health` carries it and the page shows one
line under the title. The plan string is parsed in its three dialects
from the string itself, and the clock control now rewrites only the MHz
token, so a unit never receives a plan in a form it did not write. Two
decisions made without asking, both flagged: string-driven parsing rather
than table-driven, because the table comes from notes and the string is
what the unit wrote; and no conversion of the SC Lite's integer volts,
because nobody has confirmed they are millivolts and nothing needs to
know. Synthetic SC Lite fixtures, marked as such, exercise the seam.
336 tests green (16 new); the unknown-model banner was checked in Chrome
on a scratch service against the fake miner reporting a KD-BOX. The
merge and the service restart were left for the owner: nothing in the gate is
worth a night-time restart of the live watchdog he did not ask for.
Found on the way: `pyproject.toml` still said 0.6.1; fixed to 0.6.2.

## 2026-09-14 afternoon, session P: the night's freezes read, the board that drops, resets made visible and named, gate 1 in

The owner: "have a look at the overnight run ... 7-8 adverse events over 4 hours!
See if you can find any clues what's going wrong during the night time."
From the service log and six timed reads of the miner's own logs (they
persist across reboots and covered the night): seven controller hangs
between 00:42 and 04:07, each with no log line at all, the meter falling
from 191 W to about 50 W within one sample, and six of the seven within
thirty minutes of a boot (10 of the 23 hangs on record). The 0.6.2 ladder
did what it promised: second restart five minutes after the first, plug
cycle about 7.5 minutes after the last good sample. One cycle at 02:44 was
followed by twenty minutes at 43 W with no boot. The cgminer log's
hottest-chip figure, unnamed, peaks at 93 C. Software explains none of it;
the evidence points at the power path, and the owner, who knows the APW3++
holds its output up for most of a minute after the cord is pulled, chose
to swap back to the 360 W supply and asked for the plug's off time to go
from 15 s to 120 s. Done in config.json at his word, service restarted.

While reading, the hashboard dropped off at 13:00:39 with the controller
alive (9 W); the watchdog's first soft restart did not bring it back, the
stall rule's second did, and a 64-reset cold start followed. After the
PSU swap the board failed to start at all ("Write Chip0 Reg 4 Failed",
"Init failed 5 Times"; both red LEDs on); a soft restart cured it. Third
time for that signature across two supplies: the board's power-up is
what is marginal, not one PSU. On the 360 W unit the miner draws 161 W
against 191 W at the same hashrate. The owner also fitted a larger external
fan; the note to him: the controller holds the board sensor at 65 C and
gives most of any extra airflow back as slower internal fans.

The owner: "the 64 restarts shown on the 3-day graph don't show in the
13.00-14.00 timeframe in the 24-hour graphs. This is misleading." True:
the 24-hour charts had no resets series; the 5-minute buckets carried 7,
15 and 42 and nothing drew them. Built: a resets panel under the fans
chart when served, the alarm band rule made one function and applied to
every served chart, reset counts in the tooltips. Then: "Shouldn't we
define a Reset? ... How is a Restart related to a W watchdog event?"
Proposed and built the same afternoon: one vocabulary (a board reset is
the miner reinitializing its own hashboard, counted, drawn as bars, never
a marker; a soft restart is W or your ▼; a power cycle is P), a key under
every served chart from one function, marker hover titles that lead with
the kind, a "what are board resets, soft restarts and power cycles?"
disclosure under two charts, Terms entries for the two actions. Then the
tiles: the hashrate unit beside its number, the board sensor and fan
target readings bold. Each was web files only, tested under Node,
checked in Chrome on a scratch service with a copy of the day's log, and
merged live without a restart.

Gate 1 (the model seam, from the night before) was rebased onto those
three commits, two one-line conflicts resolved, 336 tests green, merged,
and the service restarted on it; the live page shows no banner for the
SC-BOX and the health endpoint names its profile. Verified today on the
SC-BOX: the firmware exposes no per-chip temperature anywhere (icinfo
temp 0.0, the cgminer API's temp_max 0), so the owner's asked-for per-chip
temperature columns cannot be filled here; the plan for gate 2 was
revised with him (AskUserQuestion): every PGA block of minerinfo, the
hottest board named in the tile, chip columns behind a flag, built
against a capture his friend with an SC5 Pro II (four boards, on which
0.6.2 read only the first) is asked for today. The gate 2 plan:
`~/.claude/plans/cuddly-sleeping-abelson.md`.

## 2026-09-14, evening: session Q, the context-budget controls (tooling around the project, not the project)

The owner: "pick up goldbox project." The status doc's item 0, set by the owner at
the end of session P, was tooling: the ten-hour session had reached 57%
of its context window, with screenshots at 28% of it and file reads at
16%, and he had asked for controls rather than another reminder. Built
in the working root, outside this repo: three PreToolUse hooks that deny
a Chrome screenshot without a reduced scale, an unbounded Read of a long
file or PDF, and a shell command that would print a long file whole; a
shared helper; 34 tests, run green. Two decisions made without asking
and flagged: the hooks fail open (a bug in a budget guard must never
block every read, the lesson of the earlier attic hook), and they are
wired in exec form straight to the Python interpreter, no shell wrapper,
so the wrapper's Windows failure modes cannot recur. Verified through the
real launcher, not a piped payload: all three denied their probe calls
live, mid-session. The five usage rules went into the shared AGENTS.md
under session hygiene. Left for the owner: switching off the two unused
connectors, because the only per-server switch is an interactive menu and
the settings key would switch off every connector for the root. The owner
switched the two off in the claude.ai console himself and kept the global
switch on.

Then: "what could we do to limit the high token count from
claude-in-chrome ... fix the present to fix the future." The answer was
that the cost is pixels, not tool definitions: a full-HD screenshot is
about 2,800 tokens, the same at half scale about 700, a 1280 by 800
window at half scale about 340. Four levers proposed in order of size:
browser verification through a subagent so the images never enter the
main window; a smaller window before page checks; a per-session budget
of twelve screenshots and zooms enforced by the hook, with an override
only at the owner's word; a cap on the zoom region, since a zoom of most of
the page costs as much as an unscaled screenshot. Two things considered
and declined: silently rewriting a missing scale to 0.5 (the refusal is
what makes the agent ask whether an image is needed at all), and turning
the Chrome extension off per project (gbox needs it). The owner: "do the
things as you recommended." All four done: two rules, two hook
additions, both verified live. Then, at his word, the two things that had
been offered and held back: a fourth hook for the PowerShell tool, whose
`Get-Content` path the Bash hook could not see, and a cap on command
output in the settings (12,000 characters, down from 30,000), which is
the only guard for commands whose output size no text heuristic can
predict. 67 tests; both verified through the launcher. No change to gbox;
the miner was not touched; still 0.6.5 live. Gate 2 still waits for the
SC5 Pro II capture.

## 2026-09-14, later evening: session R, the cold start measured, the thresholds made absolute

The owner: "load the goldshell project, check the context after all is
stable." A cold start under the new controls, read as an experiment on
them: the ground-truth files were read in ranges (machine notes by
section, the status doc's top block and tail, one evolution entry), the
Bash hook denied one attempt to print the project AGENTS.md whole, and
the service was checked through its health endpoint rather than a
browser. Findings, from `/context` after the load: 85k of a 1m window
in use; the MCP tool definitions that had cost 79k before the session
Q change are now listed but deferred, and the two connectors the owner
switched off remain only as sign-in stubs of a few hundred tokens, not
worth chasing; the fixed cost before the first message is about 51k,
5%, and none of what remains is the owner's to trim (the built-in tool
definitions are the largest part). The loading itself was 36k of
messages. Loading the six core browser tools into a window costs about
4k, the screenshot tool alone over 2k, which is a second reason, beside
the pixels, for the rule that browser checks go to a subagent.

One question came out of the numbers: the session-hygiene thresholds
were percentages (checkpoint at 50%, restart at 70%), and on a 1m
window those are 500k and 700k, past the point where the previous
night's session had visibly drifted at 57%. Proposed an absolute figure
for the first checkpoint. The owner: "use 250k as the first checkpoint
threshold", then "update the 2nd threshold too": 350k. Both are now in
the shared AGENTS.md table with the percentages they replaced, and in
the project memory. The owner then had main pushed (the session Q entry) and
the status doc updated. Nothing in gbox changed; 0.6.5 live, 212
samples, one error, eighteen restarts and seven cycles counted from the
last day, no hold. Gate 2 still waits for the SC5 Pro II capture.

Then the session's real question. The owner: "I'm troubled by that very high
max chip temp that you saw early this morning of around 90-93C. Are we
capturing the max chip temp ... where could we put that to make it
obvious as a Danger flag ... do you think that very high chip temp is
maybe chip 8 with bad thermal paste? ... Reason this out, recommend."
Two read-only passes over the code and the data first. Finding one: the
service captures no hottest-chip figure at all. The field the tile calls
chip temperature is identical to its twin in every sample of three days,
quantized to whole degrees, never above 75, and the per-chip temperature
fields the firmware exposes read zero for all sixteen chips. The 93 lived
only in the miner's cgminer log, read by hand overnight and never saved.
With the owner's word, three reads of that log between the service's polls
(the second wasted by a parser anchored on a bracket the lines do not
start with; owned and recorded). The line, every five seconds: chip
average and hottest chip, no chip index. Over 15,333 lines and 17 boots:
the hottest chip sits a fixed 11 degrees above the average, the same
after boots and at steady state, at both clocks, on both supplies; the
readings at 90 and above are 74 single five-second samples on a level
that holds at 81 to 82; the PSU and fan change bought about 4 degrees.
Recommendation, with the reasoning written into the plan: do not
re-paste. A failed thermal interface shows twenty degrees or more and
drifts; eleven and steady is the position on the board. The trigger for
hardware work is the capture below showing the offset drifting up or the
sustained level above 90, neither visible now. The one pushback on the
ask: a since-boot peak as the danger flag would read 92 within an hour
of every boot, so the flag sits on the sustained level (median over five
minutes) with the peak beside it and the since-boot highs kept as he
asked. Design: a log read every five minutes as a fourth serialized
request, three appended columns (peak, level, chip average), thresholds
85 and 90 on the level from this unit's own distribution, the tile
renamed Hottest chip, a red series with a peaks band on the temperature
panel. Mockup as a design canvas with two tile directions and the panel,
in the dashboard's own colours. The owner: "I accept A," then asked that the
board trace not be red beside the hottest chip and that accessibility
principles apply. The triplet was run through the palette checker on
both surfaces: board blue, chips average amber, hottest chip red and
thicker, every line named at its end so identity never rests on colour.
The build is a full gate and goes to a fresh session from the plan;
this session also found the essay had not been touched since the ninth
(no rule required it), had its second half drafted from this log, and
committed it with the README's summary paragraph.

## 2026-09-14, night: session S (unattended): 0.7.0, the hottest chip captured

The owner, after the plan and the mockup of session R: "mockup looks good
including the revised colors. Build it. Go as far as you can with my 80%
remaining daily credits. Be frugal and do all the good token-saving
behaviors. See you in the AM." An unattended run, so the framing was
restated up front and the stop-and-wait conditions written down: no push
(that is at his word), no clock or settings change on the miner, no poll
cadence beyond the plan's fourth request every five minutes; the
pre-authorized list was the worktree, the branch commits, the
fast-forward merge, the service restart and a subagent browser pass.
Pre-mortem: the live log line not matching the fixture, a bad restart, and
screenshot spend; the first two were covered by reading the row the
service wrote after the restart and the health endpoint, the third by
doing every page check through a subagent.

Built test-first from the plan, in the order it gave. The parser
(`parse_chiptemps`) matches the log line on the timestamp and the two
temperatures and returns nothing else; the scrub test feeds it a fixture
with a pool-user line and checks that only timestamps and floats come
out. The poller keeps a cursor on the miner's own timestamp, takes only
the last five minutes on the first read after a start, writes the peak,
the median (the level) and the median average on the row that read the
log, and counts a failed read instead of writing an error row. Config
gained `syslog_interval` (300, floor 60, 0 off) and the two thresholds;
health serves both. The page gained the Hottest chip tile, the badge on
the sustained level, the three-line temperature panel with the
level-to-peak band and the dashed serious line, a small layout pass so
three end labels never sit on each other, and four new JS tests. The
migration was proved on a copy of the live log: 23 to 26 columns across
26,056 rows, the `.bak` written once, a second run a no-op.

Two things found on the way, not in the plan. Every heredoc through the
shell tool halves a double backslash, so `\\n` in a test string arrived
as a real newline and broke the file; the fix was to write edit scripts to
the scratchpad instead and to write files with explicit LF endings after
`write_text` had turned four files to CRLF and made the diff unreadable.
And one server test, the token endpoint's 415 answer, fails about one run
in three on Windows with a connection reset, on main as much as on the
branch; it is older than this change and was left alone and noted.

Verified, in this order: 354 Python tests and 55 JS tests green on the
branch; the migration on a copy of the live log (23 to 26 columns across
26,056 rows, the `.bak` written once, a second run a no-op); a scratch
service on the fake miner serving the thresholds in health and the three
values in 48 of 289 buckets of the series; after the fast-forward merge and
the restart, the live service up as 0.7.0 with the event line for the
header update and a first row of peak 87, level 76, chip average 66 (the
tile had been saying 65); then a subagent's browser pass in a fresh tab at
1280 by 800 that read the tile ("76 °C", "peak 87 · chips avg 66 · 58.7 °C
board sensor", the since-boot line), the badge "hashing", the five end
labels, the red and amber paths, the band, the dashed serious line with its
label and the four new key items, with no console errors. The red series
was one bucket wide at that moment, so how it draws over hours is the
morning's look. Two browser passes were needed: the first met the scratch
page's login modal and would not type even the fixture password, a rule it
holds without exception and was right to; the live page had its token in
local storage, so the second pass needed no login. The security pass ran
once at feature-complete, the policy default, with no findings: the new
surface is a regex parser over a miner response, three numeric columns, two
config integers and page code that renders numbers.

Left out on purpose: the essay chapter for 0.7.0 (item 2 of the list,
The owner's read first), the push and the tag on GitHub (his word), and the
flaky token test. Gates 2 and 3 are 0.8.0 as the plan recommended.

## 2026-09-15 morning, session T: the night's incident read, the P and H row, 0.7.1

The owner, on waking: "We had freezes & 2 power cycles and a reset storm between
06.45 and 07.45 today. See what you can learn." And: "would you add a P and
H row (powerplug codes) _above_ the 24-hour graphs? The graph tops only
currently seem to show W and S, but not P or Hold ... Plan it."

The incident, read by a subagent from the two logs and returned as
conclusions: one real freeze at 06:31 (37 W, the hung-controller
signature, nothing unusual before it); the first plug cycle at 06:40 did
not boot the controller at all (12 W for 25 minutes, below even the hung
level) and the ladder waited out its settle gap before the second cycle
at 07:06 worked; a storm of 61 board resets eight minutes after that boot,
then the board taking work without hashing it for 17 minutes until the
watchdog's stall rule sent the soft restart that fixed it. Two things
checked on purpose: the new five-minute log read is not the cause (every
freeze onset all night was 210 to 240 s after a read, never within 60, and
126 of 126 reads succeeded while the miner answered), and the hottest chip
showed nothing before the freeze. One thing the incident exposed: the
miner's log survives a power cycle, so the first read after the 07:07 boot
reported the run before the freeze (level 77 with the board at 38 C).

The chart request, planned from the code: P and H were already drawn, on
the one glyph row inside the plot's top edge, and were buried under the
string of "restart attempt failed" Ws a freeze produces (46 in the log
against 15 cycles). Design: a second row above the plot for P and H, one
letter per run of close marks on each row with the lines kept, the first
panel's unit label and right-axis title moved up with the headroom, and
the legend above the fans chart corrected (it still said chip temperature
and board sensor in the pre-0.7.0 colors; HTML above the SVG, so it
needed correcting, not raising). Three choices put to the owner with
recommendations, all accepted: no glyph for a hold's release, a page-driven
switch counts as P, the three-day chart keeps its rotated words. The owner:
"include the stale-read fix and start the build now."

Also answered from one bounded live read of the log (3.5 MB, 50,857 lines,
0.8 s, only line shapes printed): `C0` on the temperature line is the
chain, and no line in the log names a chip's temperature, so which chip is
hottest is never reported. The owner's idea for a "did the cycle boot?" check on
wall power was sized from the watchdog code as about thirty lines plus
tests; recommended as its own 0.7.2, not bundled, because it changes when
the plug fires. He has an SC5 Pro capture from a friend for gate 2.

Built as 0.7.1 on a worktree branch: `markerRow` and `dropClose` pure and
tested, the two rows in `drawPanels`, `last_boot_ts` in the parser and the
poller dropping readings older than the newest boot line, 357 Python and
57 JS tests green, merged fast-forward, service restarted 09:53, then a
subagent's browser pass over this morning's window: the H at 15:30
yesterday and the two Ps at 06:40 and 07:06 above the plot, the Ws and Ss
inside it, 21 mark lines drawn as 12 letters, the axis labels clear, the
legend right. Not pushed: at the owner's word.

## 2026-09-15 late morning, session T continued: 0.7.2, the boot check; the SC5 Pro II capture read

The owner: "1. push now. 2. Yes. 3." and the path to a friend's SC5 Pro II
capture. 0.7.1 pushed with its tag. Then the boot check as its own gate,
as recommended: after every plug cycle the watchdog books one meter read
`boot_check_minutes` (2) later; under `boot_watts` (20) the controller
never came up, and it cycles again at once, once, within the daily cap; a
second dark result is logged and left to the ladder; a good sample clears
the check; 0 minutes switches it off. The cycle action was pulled out of
the rung into `_cycle` so both callers share it. Config validated, the
ladder block and the page's ladder sentence name it, the power-cycle doc
and the plan's decision row carry the reasoning. Three watchdog tests on
the fake plug object (the dark repeat, the quiet pass and the clearing
sample, the cap and the off switch), one config test, one page test; 361
Python and 58 JS tests green; merged, service restarted 10:20 on 0.7.2
with the ladder block serving the two numbers. Not pushed.

The capture, read with the pool name masked: an SC5 Pro II on MCB_V3_3,
firmware 2.2.0, hardware 30.50.SA, plan dialect millivolts with PV. With a
token that answered every `/mcb/` request, both `/dbg/` endpoints answered
401: the debug lock the SC Lite notes described, on a second firmware
family. `devs` carries everything per board: hashrate and average, shares,
hardware errors and their ratio, nonces, a temperature string, four fan
speeds and the uptime. Nothing in gbox reads `devs` yet (the profile only
names it), so gate 2 as planned around `/dbg/minerinfo` PGA blocks does not
fit this unit; a revision around `devs` goes to the owner for a decision.

## 2026-09-15 midday, session U: the owner's second batch, the token that is the same everywhere, port 4028

The owner: "I have some more data for you from the SC5 Pro owner", a request-headers
dump of `/dbg/minerinfo` from the stock debug page, two screenshots of that
page, and a Grok transcript the owner had asked about calling the endpoint
directly. The dump had no response body and no status code, so it could not
answer the standing question (does `/dbg/` answer on that firmware once the
page is open). The Grok page, read by a subagent, repeated what firmware-api.md
already documents, with one lead: the classic cgminer socket API on port 4028.

What the data did answer came from the token itself. The JWT's payload is
fixed (audience, issuer, id 1, subject "minerd", no expiry) and RS256 is
deterministic, so the agent logged in to the SC-BOX here and compared: the
two units' tokens agree on every visible character. Every Goldshell on this
key hands out the same token. Two consequences, one for the plan and one for
owners. For the plan, the gate 2 revision had listed "a token that differs"
among the causes of the 401; that cause is gone, leaving an unlock call the
page makes, or the token race. For owners, the web password gates nothing
the miner does over HTTP: anyone on the LAN with any Goldshell's token, which
is in every helper repo on GitHub, can restart it or change its pools. The
owner had masked the token's tail before sending it, a reasonable instinct
that the finding makes moot. gbox's own password gate on the power buttons
stays, since it protects the page rather than the miner.

The port 4028 probe on the SC-BOX answered with no token at all: `devs`
carries the same fields gbox reads from `/dbg/minerinfo`, board sensor,
reboot count and overheat included, and the numbers matched the last logged
row. Caveats recorded: the response is the malformed run-together JSON
cgminer is known for, `stats` reports a max temperature of zero, and `pools`
returns the pool user, so it must never be logged. It is a candidate third
board source for the multi-board gate, and would outrank the HTTP `devs`
if the SC5 Pro II answers on it, which nobody has checked.

The owner asked the owner for four things (the status codes from devtools, the
unlock request's path, the minerinfo response text, and the 4028 lines) and
said hold. No code or documentation was changed; the findings sit in the
status doc and this entry until the answer arrives.

## 2026-09-15 afternoon, session U continued: the owner answers everything; gate 2 planned a third time

Three more batches from the owner, in the order they arrived. First the
browser's full exchange for the debug endpoint: 200, four PGA blocks, each
with its own chip and board temperatures, the unit's four fans repeated in
every block, and a status block with voltage and current that the SC-BOX
does not report. Then port 4028's `devs` and `summary`, run on Ubuntu with
the lines from the capture request: valid JSON, four boards, the same field
names as the PGA blocks, no token asked. Then a curl retest the agent had
written for him: the debug endpoint answered 200 with a Referer, without
one, and twice in a rapid pair. The two 401s from his first capture were
one-offs. There is no debug lock on his firmware.

The owner also sent Goldshell's spec sheet, which corrected the plan: the SC5
Pro II is rated 14 TH/s at 3300 W, not the 17 the previous revision had
carried. The owner's unit reads 13.99 TH/s, and volts times amps from the
firmware comes to about 3040 W, which is the DC side of a 3300 W wall
figure at a typical supply efficiency. The unit of the current field is
inferred from that arithmetic and the plan says so. A screenshot of the
stock UI gave the plan names, Hashrate, Low-power and Idle, for levels 0,
2 and 3.

The recommendation changed with the evidence and the owner took it in two words:
one parser for the PGA-block shape, fed by either transport, since the
field names are identical; the service reads port 4028 first, because it
needs no token and cannot hit the token race, and falls back to the debug
endpoint; the page, which cannot open a socket, keeps reading the debug
endpoint. Fixtures credit "a friend's unit". The plan was written as the
third revision of gate 2, with the parser signatures, the totals rule
(hottest board's temperatures stand for the unit, so today's columns keep
their meaning), a `boards.csv` beside the log, a firmware-watts figure
labelled DC and inferred, the two model rows, the fixture list with what to
strip from each file, and eight test-first tasks. One item is deferred to
The owner: the page's fallback to the HTTP `devs` endpoint, a third parser for a
lock no unit has shown. The API notes got the constant-token finding and a
port 4028 section the same afternoon. The build goes to a fresh session.

Closing the session (15:05): the owner asked what "devs" was about, since three
different things had carried the name. The answer: one cgminer command,
reachable as the debug endpoint's text, as an HTTP wrapper in the stock
UI's API, and raw on port 4028. He renamed the model table's `"devs"` value
to `"http_devs"`, agreed to drop the page's wrapper fallback, and said
build. On a reminder of the two-hour boundary he reversed that in one
line and sent the build to a fresh session. The plan, the status doc and
this narrative carry both decisions.

## 2026-09-15 evening into 2026-09-16, session V: gate 2 built, six tasks of eight

The session opened with "load the goldshell project" and, once the state
was restated, "Begin the build tasks. Delegate easy things to cheaper
stupider agents when you can. I am almost out of Claude credits for 3 days
till a new month. be frugal." Two answers set the shape of the work: skip
the security pass for now, and go ahead with the one live read the plan
needed. Later, after a subagent overran: "Keep the agent limits tight."

The build ran as an Opus session managing Sonnet executors, one bounded
brief per plan task, with every acceptance claim re-checked here by running
the commands rather than reading the agent's prose. Six of the eight tasks
landed: the fixtures and the fake miner's port 4028 listener, both model
rows with the stock plan names and the http_devs rename, the two board
parsers with their totals, the poller with its transport setting and
fallback and the new watts column and boards file, the page with its
mirrored parsers and boards table, and part of the API notes.

Three findings changed the work. The plan placed voltage and current inside
each board block; the capture has them once in the status block ahead of the
first board, so implemented literally the firmware watts figure would have
been blank everywhere, contradicting the plan's own expected number. The
executor caught that and passed the unit-level text alongside each block.
The plan also said the SC-BOX's port 4028 block lacks voltage; it carries
one, reading 0.41 in a unit that is plainly not the millivolts the other
model reports, and it lacks only current and the power identifier. The
consequence is the same either way, no watts figure on that unit, but the
reason is different and now recorded correctly.

The third finding is about the method rather than the miner. A documentation
agent, handed that correction, wrote it up as "both units carry voltage in
the status block", which is false for the older unit over HTTP. The error
was caught only because the claim was checked against the fixture before the
commit. A correction handed to an agent is not a correction until something
verifies what the agent did with it.

Pushback ran the other way once, and it was the right call. An executor's
first draft of the preset list broke an existing test; rather than edit the
test, which the brief forbade, it changed its own code to preserve today's
shape.

What it cost. One executor wrote a correct poller but never reported,
stopping three times with no hand-back at 109 tool calls against a budget of
70 and roughly 230,000 tokens. It was stopped, its work verified here and
committed by hand. Later briefs carried a smaller budget, a hard stop short
of it, and an instruction that an unfinished write-up is a success. A
standing rule for delegated briefs is worth considering: a budget, a stop
below it, and reporting as the first duty rather than the last.

Left undone: four of the five documents in task 7, and all of task 8, which
merges, restarts the service and verifies both pages. The version stays at
0.7.2; 0.8.0 waits for gate 3. Nothing was pushed and the branch is not
merged.
## 2026-09-17 evening, session W: the cold-start hashboard failure, and the settle gap that hid it

This was not a build session. It began on another machine's problem entirely
(blocking Windows 11 auto-restart) and reached the miner only because the
health payload was on screen: seven watchdog restarts today, one power cycle.
The owner: "yeah look into those 7 restarts, but they aren't much worse than recent
days. see if there are any new clues about bad box behavior."

The log reading went to a subagent with a written budget and stop-losses, so
the 6.3 MB telemetry file never entered the main context. Its two load-bearing
claims were then re-verified directly before being acted on, per the rule that
an executor's prose counts for nothing.

**The owner's impression was right, and worth recording as a method note.** Seven is
below the 09-11..09-16 mean of 8.3, and one cycle is the quietest day since
09-11. More usefully, the seven are not seven failures: they are one 95-minute
incident, with sixteen clean hours before it and three after. Counting events
per day had been hiding the shape of the thing.

**The finding.** After a power interruption the control board boots and answers
HTTP normally while the hashboard never comes up at all: zero hashrate, both
temperatures reading 0.0, fans spinning down, wall draw collapsing to two and a
half watts. The unit looks alive and does nothing. It stays there until the
stall watchdog restarts it. Five episodes, every one since 09-13, none before,
each beginning within about a minute of a power interruption.

**What it is not.** Every wear metric is flat or better than last week: mean
temperature falling, watts falling, fan speed up 2.6% at matched temperature,
today's error rate the lowest of the week, bad-nonce share at zero, no weak
chip on any day. The 09-13 hashrate step tracks the deliberate clock change
almost exactly. Nothing is dying.

**The awkward part, and the reason this entry exists.** The 6-to-8 minute
episodes and the 22-minute ones differ only because gbox's own `settle_minutes`
of 20 suppressed the stall check after a cycle. The tool was lengthening its
own outages. Worse, 0.7.2 had already added the boot check for precisely this
failure, and today it did not fire: the wall draw was three to four watts at
the moment it was due, far under `boot_watts`, and no event line was written.
Two candidate paths were found in the code - `check()` returns early whenever a
hold is active, before it ever reaches the boot check, and the boot check
itself returns silently when the watts reading is absent or high. **Which one
suppressed it was not proven, and neither was fixed.** `_check_boot` has one
call site and no test coverage. That is the more important defect; the settle
gap is a symptom next to it.

**The decision.** the owner asked for the rationale behind `settle_minutes` 20
before agreeing to change it - "It was pushed out for some reason" - and the
answer was thinner than expected. It came from the power-cycle proposal, where
it sat beside `after_minutes` 15. The 09-12 tuning pass cut `after_minutes` to
5 and `min_gap_minutes` to 5 and left the settle gap alone. An un-revisited
default, not a defended value. The empirical check that settled it: across 25
measured boots the miner is hashing within 5 to 25 seconds of its own uptime,
never longer, roughly a minute of wall clock from the relay closing. A
twenty-minute grace period for a one-minute boot.

Cut to 6 in the live config at the owner's instruction, service restarted, health
confirming. The package default was deliberately left at 20 pending a decision
on whether to follow it in code.

**Also found, not fixed:** the cycle counter disagrees with itself - the log
wrote "cycled #3 today" while the API reported one - and four telemetry columns
(`hot_peak`, `hot_level`, `chip_avg`, and `weak_chips` after 09-13) are no
longer populated, so chip health had to be inferred indirectly.

**Confidence stated plainly:** high on the trend numbers, medium at best on the
cold-start diagnosis. 09-13 is badly confounded - the clock drop, a CSV schema
change and the owner's first use of the off/on button all land on that day, so a new
box fault cannot be cleanly separated from new tool behaviour exposing an old
one. What would settle it is about ten deliberate cycles on a healthy box,
counting the failures. A standing note was added to `AGENTS.md` telling the
next session to read the aftermath of any power cycle rather than wait for
someone to notice a bad day.

## 2026-09-18 into 2026-09-19, session X: the boot check's real cause, 0.7.3, and gate 2 brought forward

The owner: "pick up the goldshell project and look at what's queued. I want to
continue with the work in progress which should be some minor fixes to v0.7.2,
commit that, then go on to the planned v.0.8. Have a look at get familiar. Start
anything you can tell is straightforward and use the new agent delegation kit."

Three things came out of it: the open boot-check defect turned out to have a
cause nobody had guessed, the 0.8 merge path turned out to be blocked in a way
nobody had noticed, and the delegation kit got its first real exercise on
`executor` and `reviewer`.

**The boot check: the cause was neither candidate on the list.** Session W had
left two suspects, a hold blocking `check()` before it reached `_check_boot`,
and `_check_boot` returning silently on a watts reading that was `None` or above
`boot_watts`. Both were plausible and both were wrong. Running the real
`Watchdog` against the fake plug in two scenarios settled it in one go: a fully
dark box writes the boot line and cycles again correctly, and a box that answers
HTTP with a dead hashboard writes nothing at all. The cause is one line in
`observe()` -- any successful HTTP sample cleared the pending check, with the
comment "it answered: it booted". A cold start answers. The check existed
specifically to catch a unit that answers while its hashboard is dead, and it
was cancelled by the very symptom it was watching for, every time. The fix uses
the `hashing` flag the poller already passes.

Worth recording as method: the two candidates in the status doc were reasoned
from reading the code, and the answer came from running it. Fifteen minutes of
probe beat two sessions of hypothesis.

**The counter defect was a labelling bug, and the owner chose the smaller fix.**
`cycles_today()` is a rolling 24-hour window; only the word "today" was wrong.
Reproduced exactly: a cycle logged as "#4 today" read as one cycle eight hours
later, because the earlier ones had aged out. Offered as (a) fix the wording or
(b) build a real calendar-day counter, the owner took (a) in one word. (b) would have
changed what the daily cap means, for a label.

**A hole in a delegation brief, found by the code rather than by the agent.**
The brief named `SEED_RE` as the hazard in the wording change and put
`gbox/web/*` out of scope. The page mirrors that regex with its own copy, which
still required the literal "today", so the dashboard would have silently stopped
classifying power cycles from the first cycle after the change. The executor
did exactly the right thing -- it stayed inside the scope it was given -- and the
defect survived because the scope was wrong. The lesson is not about the agent.
When a brief says "this regex is the hazard", the next question is what else
reads the same text, and the answer has to be searched for rather than recalled.

**The executor's scope-stop was worth more than its code.** Told to stop rather
than widen scope, it stopped on the `settle_minutes` default because one test
asserted 20 and that test was out of scope. There were six failures across four
files, not one. Had it edited its way to green it would have buried that.

**The review found three real defects and overstated one of them.** A `reviewer`
on the parent's model attacked the branch and produced three findings that all
reproduced under direct probing: a live cycle's own log line could be counted
twice by a later seed, an out-of-order seeded entry was never pruned and
inflated the count permanently, and a repeat seed reset a restored hold's
`ok_streak`. It also cleared, with evidence, the change most likely to be
dangerous -- whether gating on `hashing` could restart a healthy miner -- by
finding the `boot_watts` guard that bounds it, and it proved the new test had
teeth by reverting the fix and watching that test alone fail.

Where it overreached: it called the double-count "the overlap that actually
happens (a running service's own lines)". It does not happen. `seed_from_events`
has one call site, at service start, before anything live exists. All three
findings are latent. They were fixed anyway, each with a test that fails without
its fix, but they were not a reason to hold the merge, and the report read as
though they were. Same shape as the calibration note in the delegation kit's own
status file: the numbers were right and the prose ran ahead of them.

**The 0.8 merge path was blocked, and nobody had noticed.** The gate 2 plan ended
with "merge `gate2-pga` to main `--ff-only`". That was impossible twice over:
main had moved three commits ahead, and one of those commits added
`.gitattributes` and renormalized line endings. `gate2-pga` predates it, so
every blob on the branch was still CRLF. A plain rebase failed at commit 7 of 8,
and simply checking the branch out against main's attributes showed the entire
tree as changed -- 559 lines of 559 in `api.py`, 1538 of 1538 in `app.js` -- which
committed would have buried eight commits of real work in line-ending noise.

`git -c merge.renormalize=true rebase` is the answer; it normalizes both sides
per blob before merging. Seven of eight commits then applied clean, and the
eighth was an ordinary append conflict in this file, both branches having added a
session entry. It was proven on a throwaway branch first, and the check that it
worked is that `git diff --numstat main` after the rebase is byte-identical to
the diff against the merge base before it. The real rebase reproduced that
exactly, and the rebased branch runs 396 Python tests and 66 JS tests green.

**Version.** 0.7.3, at the owner's call, over the argument for a minor bump: the event
log's wording and two CLI strings changed, which AGENTS.md makes a bumping
change, but 0.8.0 is reserved for gate 3 and nothing here touches the log.csv
schema or the HTTP API. `/api/health`'s `cycles_today` key was deliberately left
alone so the page and any other reader are unaffected.

**Also declined.** The executor's evidence file was kept out of the repo at
The owner's word; `evidence/` is not a convention here and the repo is public. No
validation bound was added for `settle_minutes`, which remains an open decision.
The security pass stays deferred.

**Verified on the hardware, not just in tests.** The standing post-cycle check in
AGENTS.md had not been run and was overdue. One cycle since the `settle_minutes`
change, on 09-18 at 21:41: no cold-start failure, hashboard up inside a minute,
and no watchdog restart afterwards -- the regression the shorter settle window
risked did not occur. Health flat to slightly better across hashrate, watts and
temperature, with restarts per day down from 8.0 to 1.8. One data point, and it
never entered the failure mode, so it tests the shorter gap and not the fix.

## 2026-09-19 midday, session Y: what the last checkpoint got wrong, and the hardening that came out of checking

The goal, in the owner's words: "pick up the goldshell project and continue with
next actions in the plan. Stop at the end of the 0.7.x activities, before
starting the 0.8 work."

**Most of the queued list turned out to be already done.** The previous session
wrote its checkpoint at 00:30 and then, at the owner's word, pushed and
restarted the service without refreshing it. So the file still said "not pushed"
and "service NOT restarted" while the tag was on GitHub and the live process had
been running the new code since 09:56. Reading the machine rather than the file
is what caught it: the remote ref, the process start time and `/api/health`
settle the question in three commands, and none of them agreed with the
checkpoint. The lesson is not that the previous session was careless -- it did
the work and said so in chat -- but that a checkpoint written before the last
two actions is a checkpoint that lies, and the cheap fix is to write it last.

**Three more claims in that checkpoint did not survive being checked**, which is
the substance of this session. An "unexplained data defect" in the telemetry
columns was not a defect at all: those columns are written only on the rows where
the syslog read falls due, one in ten by design, and the column that had gone
quiet did so because the box stopped producing weak chips after the clock drop. A
list of four untested branches was wrong about two of them, which had been
covered for some time. And a note to correct a `--ff-only` instruction pointed at
the wrong file: the plan it named had no merge recipe at all, while the flat
instruction that would actually mislead the next branch was in this repo's own
`AGENTS.md`. Three for three, in a checkpoint whose own closing lesson had been
that a reviewer's prose can run ahead of its numbers.

**What was built.** Two small pieces of hardening, both found by reading code
rather than by any failure. `settle_minutes` was the only value under `power`
with no validation bound, and it is the one that suppresses the stall check; at
20 it had hidden a dead hashboard for 22 minutes two days earlier, so a typo of
600 would hide one for ten hours. It is now bounded. Separately, the boot check
returned silently when the plug cannot measure watts, which produced exactly the
same empty log as a box that booted cleanly -- and the standing check in
AGENTS.md asks a reader to tell those two apart. It now says which it was. Three
tests, each confirmed to fail with its fix reverted, which also closed the two
branches that genuinely lacked coverage.

**A risk recorded rather than fixed, deliberately.** `boot_check_minutes` is 2,
and the CLI tells the owner to allow two or three minutes on units other than
the one this was built against. The check cycles anything drawing under
`boot_watts` at the two-minute mark, and a cold start draws a few watts. On the
box in front of us it is harmless -- 164 W by then, measured -- and it becomes
live the moment a slower-booting model is supported. Two fixes were put to the
owner, a longer default or a second confirming reading, with the second
recommended. Changing when software cuts power to hardware is his call, not a
routine judgement to make on his behalf, so the branch carries the note and not
the change.

**Scope held.** Gate 2 task 7 was raised twice as the next thing to do, once by
the previous session's handoff and once in conversation, and it is 0.8.0 work by
its own plan while this session's instruction was to stop before that. It was
flagged as a contradiction and left unstarted rather than resolved by inference.

**Delegation.** Two scanner subagents: one read the telemetry, one read a
1013-line session transcript to recover the handoff. Neither put a raw line into
the main session. The second found the stale checkpoint on its own and said so
plainly, which is how the discrepancy surfaced at all.

## 2026-09-19 afternoon, session Y continued: the meter demoted, and a live service stopped by accident

The session's second half started from one question the owner asked about a
bound added that morning: should `settle_minutes` not simply have a minimum of
two minutes? Checking it turned up the reason a flat minimum would have been
wrong, and then a principle that reached further than the question.

**The finding.** The settle gap was timed from the moment the relay OPENS, and
the plug call blocks for `off_seconds` while the relay is open. So `off_seconds`
was spent inside the gap before the miner had begun to boot: at the owner's
`off_seconds` of 120, a `settle_minutes` of 6 was really 4, silently, and
disagreed with what the seeding path recomputed after a service restart. The
owner's verdict: "that seems like a stupid design decision." It was, and a flat
floor of two minutes would have compensated for it rather than fixed it.

**The principle, which redirected the work.** In the owner's words: the power
meter on the plug has to be an add-on value for deciding whether the controller
and hashboard are up, because a plug with a meter cannot be counted on; deciding
whether a restart worked must start with network behaviour and especially the
hashrate. Each function was checked against it rather than assumed. Two already
complied: the sample observer keys off `ok and hashrate > 0`, and the power rung
reads watts only to build its descriptive string. Exactly one violated it, the
post-cycle boot check, and badly -- wall draw was the sole decider, so on a plug
without a sensor the one mechanism meant to catch a cycle that left the box dark
did nothing at all.

**What the telemetry settled.** A question about the right check interval was
answered from the log rather than from judgement: all five known cold-start
failures drew *over* the threshold transiently in their first 30 to 70 seconds
before collapsing, so a check at one minute reads a failing boot as a healthy
one. That is why the interval now has a floor of two, and why a low reading is
confirmed before anything acts on it.

**A pushback the owner accepted.** He asked that a hold release be "confirmed by
wattage, if available". The recommendation back was to log the draw and never let
it gate the release, because the meter had read 15 W for a minute on 09-18 while
the miner hashed above 600,000 -- a glitch that would have pinned the watchdog
down. Confirmed, and the rule is now written into the code comments.

**Verified on hardware, twice.** First a harness driving the real plug driver,
real TCP and a real relay on a spare meterless plug with a lamp on it. Then the
full thing: a scratch service against a fake miner and that same plug, which ran
the whole ladder end to end and exercised the new meterless path through the real
poller and watchdog. The bench run found a defect no unit test would have: the
repeat-cycle line printed its "no meter" note twice. It also showed the restart
ladder can reach its own power cycle before the boot check returns a verdict when
the settle gap is shorter than twice the check interval -- benign, same remedy,
and recorded rather than fenced off with a validation rule that would have
blocked the minimum the owner asked for.

**A real mistake, and what came of it.** Cleaning up the scratch service, a
command that selected processes by matching their command line also stopped the
owner's live mining watchdog. Both run identical command lines, so the filter
could not have distinguished them; it was not a careless shortcut but an
impossible one. Down about twenty seconds, counters intact through event-log
seeding, miner unaffected. The owner asked what would stop a future session
repeating it, and was told honestly that documentation alone was worth perhaps
40 percent, evidenced by four cases in this same session where written-down facts
had failed to change behaviour. So the fix is three-layered: a hook that refuses
the dangerous command shape and names the alternatives in its refusal, a pid file
each service writes into its own data directory so there is a precise handle at
all, and only then the prose. The hook denied its own documentation on first
firing, because the write-up quotes the commands it bans; heredoc bodies are now
treated as data.

Shipped as 0.7.4. A patch: nothing here touches the log schema, the CLI surface
or the HTTP API, and 0.8.0 stays reserved for gate 2 and gate 3, which this
session was told to stop before and did.

## 2026-09-19 evening, session Z: gate 2's docs, and the bug a plain scratch run found

**The goal, in the owner's words:** "pick up the goldshell project, let's build the rest of the things in the plan."
Read as: finish 0.8.0. Gate 2 had two tasks left (docs; verify and ship). Gate 3 (`gbox discover`, log rotation)
has never had a written plan, so it was scoped as the next gate, not squeezed into this one.

**The rebase was a non-event.** The plan and AGENTS.md both warn that `gate2-pga` holds CRLF blobs. It no longer
did: session X had already rebased it past the line-ending commit, so it was simply eleven commits behind main. The
renormalizing recipe ran clean anyway, eight commits, no conflict, and the diff against main was byte-identical to
the diff against the old merge base. A warning that outlives its cause still costs a reader a check.

**Task 7, docs.** `firmware-api.md` needed nothing; sessions U and V had covered it. The capture request now leads
with the two port-4028 reads, which need no token, and "skip this on Windows" is gone: a bash `/dev/tcp` form and a
PowerShell `TcpClient` loop replace it. Both were run as written against the fake miner's 4028 listener before they
went into a public how-to. The README gained a "Which miners" table that claims support for the SC-BOX only and
says what every other row was built from. The plan was asking for an edit to a supported-models table that did not
exist; it was written rather than skipped.

**The finding.** Task 8 calls for a scratch service on the fake SC5 Pro II. Run against the fixtures exactly as
they are, it logged nothing: the capture has no icinfo file, the fake answers 404, and the poller tolerated only a
persisted 401. Every SC5 test had set `dbg_locked_icinfo=True`, so 409 green tests never saw it, and the page side
already swallowed any icinfo failure. On the friend's unit, where icinfo is unproven, a 404 or 500 would have cost
every row. Fixed narrowly: an HTTP error status on icinfo blanks the chip columns only until icinfo has answered
once in the run. The alternative, tolerate it always, was rejected because on the SC-BOX a blank row writes a zero
into `nonces_good`, which `series.inc` reads as a counter reset before adding the run's whole count again. That
claim was first written from memory with the wrong module named, then checked against the code and corrected.
The fix is its own commit so it can be dropped. Known edge, not handled: a unit whose icinfo fails first and
answers later gets one inflated bucket on the errors chart.

**Not done, and why.** The page check of the scratch service did not run. The browser extension was connected to
a browser on a different machine, whose 127.0.0.1 is not this one; the subagent reported connection refused while
`curl` on this machine got 200. Left unverified and said so, not replaced with a weaker check. Merge, service
restart, the live page check and the push all wait for the owner. The security pass stays deferred to 0.8.0
feature-complete, which is after gate 3.

**The machine got in the way.** The first full suite run hung on a `MemoryError` at 192 tests. Commit charge was
60.5 GB against a 60.6 GB limit, with 8.4 GB of it in nonpaged kernel pool after about 39 days of uptime. The rerun,
one module at a time under a timeout so a memory failure would show per module, was green: 409 Python, then 411
with the two new tests across the modules the fix touches, and 66 Node.

**Later the same evening: merged, restarted, and gate 3 planned.** the owner's answers, verbatim: "1. yes, merge and
restart; 2. keep it 3. yes size cap is OK. yes, hold the security pass." The whole suite ran once more on the final
branch (411 Python, 66 Node), main was fast-forwarded, and the live service was restarted by the pid its own pid
file and the port's listener agreed on. About fifteen seconds down. The proof of the restart could not be the
version string, which stays 0.7.4 until gate 3, so it was the new start time, the log header migrated to 27
columns, `/api/boards` answering, and the absence of a "port 4028 closed" line: the SC-BOX is now read over 4028.

The "yes" to question 3 bought one read of the SC-BOX, timed between two polls: `/mcb/status` answers with no
token and carries the model string. So `gbox discover` needs no credential at all. The agent lost the first
reply's body to a path slip between two shells and said so before making a second single read. On rotation, the owner
chose a size cap over monthly files. The agent then changed the simple version it had offered: a bare rename would
blank the 24-hour charts and the trials table at the moment of rotation, so the plan carries the last 72 hours into
the new file, which needs no reader changes. That change is flagged in the plan for the owner, along with the one open
number, the default cap. Not pushed; the page checks still wait for a browser on this machine.

**The page checks, once a browser on this machine was connected.** the owner: "push it; 72h carry-over and 25 MB are
fine. Chrome is running. check it first to verify you can control it." Pushed. Three browsers were connected and
the session still pointed at one on another machine; the one Windows browser was selected on the owner's instruction
and confirmed by device id and by the page reporting its own platform, because the tool's reply named it
"Browser 1", the label the Mac had carried a moment earlier. Both checks were done as DOM reads, no screenshots.
The live SC-BOX page passed: boards table hidden, two fans, plug watts, no stray NaN. The scratch SC5 Pro II page
passed on boards, fans, the DC power figure and the plan names, and failed on something nobody had listed: the
unit's settings carry no fan target, and the page printed "target NaN °C", "undefined °C", and offered a working
"set target" button that would have written a field the firmware lacks. Fixed on the data the unit wrote, not the
model table, and checked again in the real page. Second defect of the evening found only by running the thing
against the fixtures as they are; both had green suites above them. Left on branch `sc5-no-target` for the owner's
word, since merging web files changes the live dashboard at once.

**Merged the same evening.** the owner: "yes, merge and push it." The fan-target fix went to main by fast-forward and was
pushed; no restart, since no Python changed and the service serves the page files from disk. The live SC-BOX page
was read once more afterwards and still showed its 65 °C target and its control, so the fix touched only the unit
it was for. The gate 2 worktree and its branches were then removed, the pre-rebase backup last and at the owner's word,
because its rewritten commits needed a forced delete. Main is the only branch. Gate 3 is next, in a fresh session.

## 2026-09-19 late evening into 2026-09-20, session AA: gate 3, four tasks of six, and two bugs only running found

The owner opened with "open the goldshell project" and one line of scope: "STATUS.md's top block and
`~/.claude/plans/gate3-0.8.0.md` carry everything it needs." The session restated the brief before acting, checked
the repo, the live service and the machine's memory headroom rather than trusting the status file, and offered
three ways in. The owner picked the first: make the worktree, take a baseline, start task 1. The baseline mattered more
than it looked, because the previous session had left one module unrerun and the machine had hit its commit limit
that afternoon; run one module at a time, the suite came back at 411 Python and 67 Node, matching the checkpoint
exactly. That is the first checkpoint in a while whose numbers were right.

**Task 1 corrected a fiction in the test double.** The firmware answers `/mcb/status` with no token, read off the
real unit the evening before, but the fake miner demanded one on that path. Every `discover` test would have agreed
with a fake that behaved unlike the thing it stands for. Three tests now pin the corrected shape, including one
that keeps the fake strict about a *wrong* token, which nobody has ever tested against the firmware and which is
labelled unverified in the test, in the commit and in `docs/firmware-api.md`, whose "all need the token" heading
was simply wrong.

**Task 2 built the module, and a test caught the design.** The first cut matched the skip list on the host part
alone, which is right on a real network where every address is bare, and wrong in the suite, where two fake miners
share a loopback address and differ only by port: skipping one skipped both. The rule became host and port, with
either side lacking a port matching any port on that host. One reading of the plan needed a decision. "More than
1022 hosts (/22) is refused" can mean a /22 is the widest allowed or the first refused; the session implemented the
former, said so in the commit and asked. The owner: "1, carry on with task 3."

**Task 3 found a bug that was not this gate's, by running the command instead of only testing it.** The plan carried
that instruction forward from the previous session, and it paid twice. Pointed at the SC5 Pro II fixture, the new
command died with a character-encoding error and lost the row. The cause was old: that unit's model string holds a
Unicode roman numeral, recorded in the model table as the exact bytes from a friend's machine, and a Windows console
cannot encode it. Printing it raised `UnicodeEncodeError`, which is a `ValueError`, which the command line already
caught and turned into a terse error and a non-zero exit. The same path runs under `status` and `chips`, so those
commands had been failing that way on Windows against that model for as long as the table has held the string, and
no test saw it because tests print to a buffer that accepts anything. Output now falls back to the stream's own
encoding with replacement, and three tests hold it against a real code-page stream. The same run prompted stripping
non-printable characters and capping field lengths in the probe: a sweep asks every address on the subnet, anything
can answer port 80, and whatever answers gets printed to a terminal.

**Task 4's margin came from real data, not from the plan.** `rotate` carries the recent rows into a fresh file and
archives the whole old one, so no reader changes. Run against a copy of the live log, never the live one, the
24-hour series was identical across a rotation and the 72-hour series was not: of 145 half-hour buckets exactly one
differed, the oldest, with 29 samples where it had had 60. Carrying exactly the window leaves a reader asking for
exactly that window with a half-full bucket at the edge, and the three-day errors chart asks for exactly 72 hours,
so the plan's own done-when was failing by two rows. A two-hour carry margin fixed it and both series now match.
The session also widened the plan's `PermissionError` to `OSError`, because the same failure is a different
exception on macOS, and because catching the base class is what let the failure path be provoked by standing a
directory in the working file's place, in a suite that contains no mocks and should not gain its first one here.
Reported and accepted in the same breath: the trials table reads the whole file, so it drops from 93 segments to
19, 75 of them older than the carry by the owner's earlier choice, and the oldest survivor clipped at the boundary.

Left for the next session: the wiring, the release, and the one security pass. Nothing is wired yet, so the running
service is unaffected by any of it. No sweep was ever run against the real network, no test touched the live data
directory, and the service that has been logging since the previous evening was not stopped or restarted.

## 2026-09-20 morning, session AB: gate 3 finished, and a security pass that found the sweep pointing at a VPN

**The goal, in the owner's words:** "pick up goldshell project", and a minute later, while the baseline suite
ran, "verify the service started". No other instruction all session. The previous checkpoint named the
next action precisely enough that none was needed: finish gate 3, task 5 then task 6.

**The service had restarted itself, and that was worth saying out loud.** The machine rebooted at 10:01
after the previous session's memory trouble, and the service came back at 10:06 on its own. Verified
rather than assumed: the pid in its own data directory names a live process, that process owns the
listening socket, the sample count advanced over seven minutes, and the log grew. The reboot also cleared
the leaked kernel pool that had been squeezing the last session, so the suites ran one module at a time
out of caution rather than necessity.

**Task 5 was the wiring, and it was uneventful, which is what a plan is for.** The config block, the cap
checked before every append for both CSVs, the event log carrying lines rather than hours because that is
what the watchdog seeds its daily caps from, the health field, the page line. The continuity test is the
gate's done-when made executable: over a seeded six-day log, the 24 h and 72 h series and the trials
segments inside those windows are identical before and after a rotation. It compares the windows the
charts draw and not the whole-file trials result, because the addendum had already established that the
whole-file result legitimately changes.

**One thing was built that the plan did not ask for, for the reason the plan had already accepted once.**
Task 4 closed the crash window for `log.csv` by promoting a stranded working file at service start.
`boards.csv` and `events.log` had no equivalent, so the same crash would have left the only copy of the
carried rows in a working file while a fresh empty one grew beside it. Each now finishes its own
interrupted rotation at its next write.

**Then the security pass, and it earned its place twice over.** It ran as a fresh-eyes review over the
whole gate, and the two findings that mattered were both things the tests could not have caught, because
both were about the world outside the test directory.

The first: `gbox discover` with no arguments asked the default route which network to sweep. That is right
on an ordinary machine and wrong on this one, where a VPN client owns the default route, so the answer was
a public address belonging to the VPN provider. A bare `gbox discover` would have sent one request per
address into a stranger's network through the tunnel, while the miner sat on the LAN two feet away. This
was one command away from being found at any point in the gate and nobody ran it, because the plan
reserved the live run for the owner and the agent honoured that; the sweep was never run, but the address it
would have swept could have been printed at any time. The command now discards a routed address that is
not private, falls back to the machine's own private addresses, asks for `--subnet` rather than guessing
when there is none, and prints the subnet and the address count before it starts.

The second: rotation could run on every poll. If the carried window does not fit under the cap, the fresh
file is born over the cap, so the next poll rotates again, and each rotation replaces the archive with the
rows it has just carried. Everything the first rotation set out to preserve would have lived for one poll
cycle. The settings that reach it are ones the validator accepts. It was reproduced before it was fixed,
three rotations in three polls, then fixed by stopping after a rotation that did not help and saying which
of the two settings to change. The distinction that makes that safe is between a rotation that could not
run, which is transient and must be retried, and one that ran and did not help, which must not.

Four smaller findings were fixed the same way: any range on earth was an acceptable `--subnet`, redirects
were followed so one device could point the sweep elsewhere, the skip of the configured miner was defeated
by a scheme or a path in a config value nothing validates, and deferred-rotation event lines carried the
Windows exception text, which names the data directory and the account, into a log the dashboard serves.
Four more were written down and deliberately not built, each with its reason, in `docs/security-notes.md`.

**What was left for the owner, and why.** The branch is not merged and not pushed. The live service still runs
the previous version. The one live `gbox discover` run is his, as the plan always said. Merging is his call
for a reason that is easy to miss: the running service serves the web files from the main checkout on every
request, so a merge changes the dashboard in front of him before anything is restarted.

**Housekeeping worth recording.** Two real addresses reached code comments, a test and a commit message
while writing up the VPN finding, one of them a public address tied to the owner's own VPN session. The repo is
public. They were scrubbed and the commit amended before anything was pushed. The finding reads the same
without them.

## 2026-09-20 midday, session AB continued: 0.8.0 landed

**The owner's word, in full:** "do all, one at a time starting with merge". The four things the checkpoint had
listed as his: merge, restart, his live sweep, tag and push.

**Merge and restart.** The fast-forward was clean and the suites ran again from the main checkout, which is
the tree the live service actually runs from. Between those two moments the dashboard was already serving
the new page against the old service, which is the hazard that made the merge his call rather than an
agent's; the page degraded exactly as designed, printing nothing where the log line goes, because the old
health payload has no log block. The service was then stopped by the pid in its own data directory and
restarted from the Startup launcher, and came back on 0.8.0 with the watchdog on, the plug armed, and the
log line reporting 9.1 MB against the 25 MB cap. Nothing rotated, and nothing will for weeks.

**The live sweep, at last, and it behaved.** It named the subnet and the address count before asking
anything, said that a service was running, skipped the configured miner and found no other unit. That
leaves the gate's own done-when half met, because the plan asks for the sweep to list the SC-BOX and the
default path deliberately does not probe it. Rather than stop the live service for a clean sweep, one
probe was sent to the configured address alone, timed into the gap right after a sample landed, which is
the same single-request treatment session Z used to establish that the status path answers without a
token. It listed the unit with its model, firmware and hardware, and the next poll was clean: no error, no
gap in the log.

**Running the release found one thing no test had.** The line the security pass added, the one that gives
an operator their single chance to stop a sweep of the wrong network, repeated itself on the single-target
path: "sweeping 1 given address, 1 address, one request each". Fixed, with a test for each of the two
shapes. It is a small thing and it is also the fourth time this gate that running the code found something
the suite could not, which is the argument for the habit rather than for the fix.

**Tagged and pushed.** v0.8.0, annotated, with the release notes naming both gates, the trade rotation
makes, and the two security findings that mattered. The branch and its worktree were left in place for
The owner to clear.

## 2026-09-20 afternoon, session AB continued: "does it truly follow the default gateway?", and 0.8.1

**The owner's question, verbatim:** "verify how the network discovery works. Does it truly follow the default
gateway?" He was checking a claim the session had made in passing, and the claim was loose.

**The answer was no, and the checking mattered.** The code never read a gateway and never parsed a routing
table. It opened a UDP socket towards a reserved address, asked the socket which local address it had been
bound to, and took that. That is a route lookup for one destination, and the answer lands on the default
route only because nothing more specific matches. Verified from both ends: the operating system's own route
query named the same tunnel interface for that destination, and the same call towards an address on the
house LAN named the Ethernet instead, which is what proves it is per-destination rather than a gateway
read. The "no packet is sent" line in the docstring also held: two thousand connect-and-read cycles moved
the machine's UDP datagram counter no more than an idle window of the same length did.

Three limitations came out of that check, and the third is the one that mattered. The prefix was assumed to
be a /24 and never read. The fallback path resolved the machine's own hostname, which is name resolution
rather than routing. And the morning's security fix, which refused address ranges that are not private, was
the right fix for the VPN in front of it and the wrong test in general.

**The owner's instruction, verbatim:** "make the subnet size checked via the router's data! DOn't assume
anything, and write hard rules to NEVER use the VPN to determine address ranges. LAN is LAN. No Further
reach." Then, while the work was running: "Put a special rule that 169.254 prefix addresses are NEVER used.
By definition those are not connected, so don't even consider them. Think about any other 'smart, network
first principles rules' should be applied to not do stupid things when I've lost LAN or Internet
connectivity, or if there are other exceptional conditions."

**He was right about the hole, and it was a real one.** A corporate or WireGuard VPN hands out private
addresses. They pass every "is it private" test and are exactly as wrong to sweep as a public range. The
test had to become what the interface *is*, not what it carries.

**What was built.** A new module whose only job is to say what this machine's network is, reading the
operating system's interface table: the address, the prefix the router handed out over DHCP, the interface
type, the medium, the driver and the link state. Nine rules, each with a test, and the rules were written
into the repository's own agent instructions so the next session meets them before the code. A tunnel is
never a source of a range. The prefix is read, never assumed. The routing table is not consulted, and a
test reads the module's own source to keep it that way. Link-local addresses are never a network, in either
direction: not chosen, and refused even when asked for by name. A disconnected link is not a network, since
a lease outlives its cable and sits in the table looking healthy. A LAN that overlaps a tunnel's own range
is refused rather than preferred. Two candidate LANs are a question. Nothing resolves a name or needs the
internet. And a sweep where every address fails at once reports a dead network with its own exit code,
rather than reporting no miner found and sending the owner to look at a miner that is fine.

**The judgement call worth recording.** Container and subsystem bridges carry private addresses on Ethernet
media and would have passed every rule, so they are excluded by name. The line was drawn deliberately on
the other side of a bridged network interface: that is the real network on a machine whose owner bridged
their card, and excluding it would have broken the setup of the person most likely to have one.

**Two ideas considered and not built,** both additions rather than rules: seeding a sweep from the
neighbour table as a fast first pass, which only knows hosts that have spoken recently and needs a parser
per platform; and testing the gateway before sweeping, which invents a failure mode on any network that
drops that kind of probe.

**Verified on the machine, then released.** The sweep now names the interface its range came from before it
asks anything. The interface query was checked against both editions of the Windows shell, since the newer
one is not present on a default install. Suites 573 and 68, green. Tagged 0.8.1 and pushed at the owner's word.
The running service was left on the previous version: nothing in the poller or the server changed, and only
the discover command behaves differently.

## 2026-09-20 evening, session AC: "seems down-ish", two incidents, and a log that erased itself

**The goal in the owner's words:** "open the goldshell project. Then scan the miner and see what's happening.
Seems down-ish." No code was in scope. It became the first time the tool was used to diagnose a live
fault while it was happening, and it showed what the tool does not keep.

**How the scan was done.** Entirely from the service's own files and its health endpoint at first, so the
diagnosis added no traffic to a miner that was already struggling and did not collide with the watchdog
mid-ladder. The agent held off on any manual restart or plug action for the same reason, and said so. The
miner's own log was read only when the owner asked for it, as one request timed into the gap between two of the
service's polls, with long tokens masked and the copy deleted after reading.

**Incident one, 17:13.** Forty-three hours of steady hashing, then the mining process on the box restarted
with nothing in its log beforehand: no error, no overheat, no pool trouble, just 37 seconds of silence and
a start line. For five minutes it could not write to the first chip in the chain. The watchdog's first soft
restart made it worse (the controller came back seeing no board at all, 3 W at the plug) and its second
fixed it. Sixteen minutes down, no human action.

**A prediction the agent got wrong, and the correction.** It told the owner the next rung would be a plug cycle.
It was a second soft restart. The watchdog only considers the plug when the miner is unreachable, and this
miner answered throughout; that has been the design since 0.7.4. The agent flagged its own claim as
unverified, then read the code and withdrew it.

**Incident two, 18:45, and the owner's hypothesis.** the owner noticed that after the recovery the plug read 162 W
where it had read 184 W all day, and that after a second burst of board resets it was back at 184. He
asked whether one or two chips had been absent. The per-chip nonce counts in the service log answered that
directly: all sixteen produced at their normal rates in the low window (9,035 good nonces an hour against
9,154 before and 9,151 after). Same work for 22 W less, and each step back up passed through a single
221 W sample. That points at the supply or regulator voltage, which is a hypothesis and recorded as one.

**The finding that changed the design.** When the miner's log was read a second time to look at 18:45, it
had truncated itself: 3.8 MB two hours earlier, 36 KB now, starting after the window of interest. The
evidence was gone. An earlier guess that the truncation had caused the 17:13 restart died at the same
moment, since this truncation came with no restart. Two gaps followed from the evening: the service parses
the board's voltage on every poll and drops it, and it fetches the whole miner log every five minutes and
keeps only the temperatures.

**Proposed, not built.** A 0.9.0 (a new log column is a format change, so a minor bump by this repo's own rule) that logs the reported voltage as a column, and that classifies the
non-routine lines of the log read it already makes into labels and counts in a small file. Labels from a
fixed whitelist, never the text, because the miner's log repeats the pool user and a mask is a blacklist
that fails open. The agent named its least certain assumption: the voltage field may echo the setpoint
rather than measure anything, in which case the column can show the firmware changing its mind but not the
hardware sagging.

**Considered and declined:** a new watchdog rung for a miner that answers but has lost its board. The
existing ladder fixed the one case seen, and one case is not grounds for a rung that cuts power.

**Left as it was:** the miner, the plug, the service and the code. The hardware suspicion (power brick or
board connector, since the failures were at the first chip and not the known marginal one) is the owner's to
check by hand.

**The owner's follow-up, and what the history said.** "Do you see any change in rules that are suggested by the
behavior? We're still getting good uptime." Rather than answer from one evening, the agent counted both of
the day's signatures across the fifteen days of log. Twelve reset bursts, every one healed by itself inside
two and a half minutes with the watchdog rightly silent; six episodes of a controller answering with no
board behind it, none of which ever healed until the stall rule's restart arrived, six to twenty-two
minutes later. So the answer was one rule, not several: leave the five-minute stall window alone, because a
quicker trigger would have interrupted a self-healing miner twelve times out of twelve, and give the
board-absent signature its own two-minute soft restart, because waiting there buys nothing. Worth about
0.15 percent of uptime, which the agent said plainly is small. Added to the proposal as a candidate, to be
built only on the owner's word, and kept a soft restart rather than a power cut.

## 2026-09-20 late evening, session AC continued: 0.9.0 built on a branch, from the evening's own evidence

**The owner's answers set the scope.** A separate file for the miner-log summary; build the board-absent rule,
after the other two; and on the deliberate soft restart the plan wanted as a final check: "I'm ok with 1
soft restart, but before you do it, I want data on what % of times a soft restart appeared to cause
additional issues within the next 30 minutes (maybe not causation, but maybe more than coincidence?)". He
also asked what the security pass would cost and whether it belonged in another session.

**The data he asked for changed the plan.** All 17 soft restarts the miner actually received in 15 days,
classified on the following half hour: 6 clean, 6 recovered and then had another issue, 5 got worse first,
against a 0.7 percent baseline for healthy half hours. The agent said plainly that most of that gap is
selection, since a restart is only sent to a miner already in trouble, and picked out the subset that
speaks to cause: of 4 restarts sent while the board was still present, 3 lost the board. Small, but it
matches the cold-start failure this unit already had on record. So the recommendation was not to restart a
healthy miner to test a parser, and the release's done-when was written so that it does not need one. The
same numbers shaped the rule: only a board that is already absent gets the shorter window, because that is
the one class a restart never left worse off.

**On the security pass:** small (one new untrusted input, one new reason for an action the watchdog could
already take) and in a fresh session, which the working rules require anyway: the session that built it
does not verify it.

**What was built, test-first, one commit per task.** The voltage column, stored exactly as the firmware
reports it because the SC-BOX's unit is undocumented. A classifier that turns the miner log's non-routine
lines into labels from a fixed table, and a poller change that writes them to a small file from the read
the service already makes, so the miner sees no new request. The board-absent rule, with the model profile
deciding where it may fire: the SC-BOX alone, because resemblance to it is not evidence. A sibling model the
table otherwise treats as identical was deliberately left out.

**Found by building.** The classifier needed its own read cursor: with the board absent the miner writes
failures and no temperatures, so the existing cursor never moves and every read would have re-counted the
incident. The repository refused the first fixture's name, because an ignore rule exists to stop a real
miner log being committed; the fixture was renamed to the existing convention and the guard left alone.
The older real capture in the fixtures showed the start banner's pool line, the very line that carries
the user, arriving as an unknown shape, which is the case the label design exists for. And the model table
is mirrored in the page's script, with a test that keeps the two equal, so the new profile key had to land
in both.

**A correction the agent made to its own draft.** The proposal first called this a patch release. The
repository's own rules say a log format change is a minor bump, so it is 0.9.0. An early draft also said
five of six board-absent episodes followed a power cycle; the event log showed two.

**Left for a fresh session:** re-verify, the one security pass, merge, tag, restart the service at the owner's
word, and confirm a voltage value and a first label row on live data. Not merged, not pushed, service
untouched.

## 2026-09-21 just after midnight, session AD: the fresh-session verification, one security pass, and 0.9.0 live

**The goal, in the owner's words:** "pick up the Goldshell project and carry forward with the specified security
testing after any small outstanding changes." The session worked from the written brief the build session
left, restated it, and found no outstanding changes: the branch was exactly as the checkpoint described.

**Verification in a session that did not build it.** Every test module was re-run one at a time with the
failure names kept this time, since the build session's script had lost one. The counts matched the build
session's evidence: 627 Python and 68 Node, all green.

**One security pass, as planned.** A single reviewer, briefed with five questions and a tool budget, read
the diff and probed the classifier with hostile input. Nothing critical or high. The miner's log text
cannot reach the file, the event log, a terminal or the API; no pattern backtracks (the worst case, 4 MB of
tiny lines, took about a second); the new restart rule stays under the daily cap and can never reach the
power plug. The agent checked each finding against the code before acting on it.

**What it did find, and what was fixed.** The timestamps are the one place the miner's own characters are
written, and they were looser than the design claimed: `\d` in a Python pattern matches any Unicode digit,
and nothing checked the date was real. Worse for the evidence the release exists to keep, one line stamped
in the future would become the reading cursor, and reads would then alternate between skipping everything
and counting the same lines again. The reviewer proposed validating each timestamp; the agent added one
thing, skipping any line stamped after the log's own last line, because a real clock glitch into a future
year is a valid date and validation alone would not stop the loop. Also fixed: a full `minerlog.csv` stayed
unwritten until a restart although its message says moving it aside starts a new one, and the config
accepted NaN and Infinity for the new setting. Each fix came with a test that failed first. 632 Python and
68 Node green afterwards.

**Left for later, at the owner's word.** The log read itself has no size cap. It predates this release, and a
plain cap would keep the oldest part of the log and drop the newest, which is the part everything reads,
so it needs a design rather than a fix. Recorded in `docs/security-notes.md` as open.

**Released.** Fast-forward merge, tag `v0.9.0`, pushed at the owner's word. The live service was restarted onto
it at his word, by the pid in its own pid file, after the log was copied aside by hand (an old backup
already existed, so the migration would not make one). Confirmed: health reports 0.9.0 with samples
advancing and the two-minute board-absent rule on; the log gained its voltage column with no ragged rows,
and new rows carry a value. The miner itself was not restarted. The first label row will appear the next
time the miner re-initialises its board on its own; nothing was done to provoke one.

## 2026-09-21 midday, session AE: a lost session that wasn't, a 162 W mystery, and 0.9.1

**The ask.** "Something was in process in a session from last night ... but the session was lost this morning due
to a crash or a power outage. Check if anything was left un-done or un-written." Then: "Look into the 162W
operation first ... I'll take it, but see if you can find some clues. Then do the 1) list of activities as
recommended. We will expect to merge after the bug fix, and I pre-authorize a service restart."

**Nothing was lost.** The late session's transcript ends on its own final summary after the release, the
checkpoint and the memory update; the repo was clean and level with GitHub. The outage came seven hours later:
logging stops at 07:27, the PC booted at 09:29, and the service came back by itself from its Startup entry. The
miner went down too (2 W, the web backend answering 500) and two watchdog soft restarts brought it back.

**The standing power-cycle check.** At 04:22 the miner stopped answering, both soft restarts timed out, the plug
cycled it at 04:31 and it hashed a minute later. A burst of addressing and self-test failures at 04:37 healed on
its own within a minute. The item left open last night closed: `minerlog.csv` now exists and holds no pool user.

**The 162 W state (the owner's question).** A scanner over the whole log found seven stretches of at least 15 minutes at
about 162 W instead of about 182 W since 09-14, three of them today, one still running. Same clock, same fan
speeds, hashrate within 2 %, all 16 chips producing at matched rates (per-chip ratio 0.95 to 1.06), and boards 3
to 4 C cooler. That last point argues against a metering artifact: less heat on the board means less power really
went into it. The starts are spread across the day, and one began with no event at all, so it is not a restart
side effect; a power cycle did not end one either. About 234 J/TH against 257. The best-supported reading is a
lower supply voltage at the same work, but nothing measures it: the firmware's `volts` figure stayed 0.41 in
both states, and whether it is a measurement at all is still open. The owner takes the efficiency; no change made.

**Three bugs one outage exposed, fixed as 0.9.1.** (1) The miner's clock restarts at 2007 after a cold boot until
it reaches a time server, while its log keeps the run before. Compared by timestamp, the whole previous run then
looked newer than the cursor and `minerlog.csv` counted it a second time. (2) The same comparison put the previous
run's 79 C peak on a row one second into the miner's uptime. Both now read the log by position: the cursor is
found where it sits, and temperatures keep only what follows the newest run start. (3) The service started while
port 4028 was still closed and settled on the fallback source for the whole run, which carries no voltage, so
`volts` went blank from 09:44. It now decides only once the fallback actually answers. Each fix had a test that
failed first; 640 Python and 68 Node green.

**One review pass.** Nothing critical or high. Its low finding, that a pool user containing a run-start phrase
could move the run start, was fixed (the pattern is now anchored). A medium one was deferred and recorded in
`docs/security-notes.md`: a miner that never gets network time repeats the same 2007 stamps every boot, so a
cursor can match the wrong boot. The old comparison also lost lines in that case, and a fix needs a design.

**Release, recorded after the fact.** This entry was committed before the push. At the owner's word, 0.9.1 was pushed to
GitHub at 13:50 on 2026-09-21 (main `bc8c699`, annotated tag `v0.9.1`), and the live service had already been
restarted onto it at 13:38 with his prior authorization.

## 2026-09-21 evening, session AF: designing for outages, no code

The owner asked to design the deferred finding that a miner which never gets network time repeats its 2007 stamps each
boot. Then he widened it: "We must build in handling for any such 'no NTP feed' for some time (a few hours) or
'forever'", and power here is erratic. Storms take the grid and the ISP together, a Powerwall carries the house, and
when it runs low "I'm just gonna run around the house and start pulling plugs". Nobody presses Hold on the page in
that moment, and hosted-site operators don't shut down gracefully either.

**The rule adopted.** gbox acts only on evidence that points at the miner itself. When an observation could mean
the path, the power or the pool is down, it logs once and waits, and spends nothing from its daily caps. The owner on
why gbox has no AI in it: it can count on neither internet nor a local model, and "simple sequential logic and
timers is perfect for an unforgiving environment".

**What gaming the sequences found**, from reading the code, none seen in the field. The stall rule would soft-restart
a healthy miner every ten minutes through an ISP outage, and earlier data says such restarts often lose the board.
A cycle never reads the plug's meter, so a miner hashing behind a dead switch, or one whose cord was pulled, still
gets cycled. The worst one is about recovery: failed restart attempts during a LAN outage count against the daily
cap, so an outage of about two hours spends the budget that this morning's bring-up needed. A PC that dies mid-cycle
leaves the relay off, and gbox then reads that as "off on purpose". The plug's button toggles, which races a cycle.
Two limits came from the repo's own rules: no default-gateway probe (the routing table is off limits), and no
`pools` command (it carries the pool user).

**Decisions (the owner).** Split into two gates: 0.10.0 (log read by position, a pool-down hold on the stall rule, a
meter veto on cycles, and "LAN dark" meaning nothing is sent or counted), then 0.10.1 (interrupted-cycle detection,
relay re-read, miner identity). One restart after 8 hours of pool outage "just in case". 10 W counts as unpowered.
An interrupted cycle is a config option, defaulting to leave the relay off with a loud notice. The owner's devices
already have DHCP reservations, so the identity check is for other owners. The plug has no power-on setting;
whether it restores its last state after an outage is a hand test for later.
Brief for a fresh build session written outside the repo.

## 2026-09-21 night, session AG: the other developer's repo, a voltage that isn't one, and an SC Lite on record

**Goal.** the owner: "read this repo and learn more about the Goldshell SC Lite", pointing at the other developer's
goldshell-config. The developer owns an SC Lite and wanted what gbox knows about the SC5 Pro and Pro II; the owner
wanted the SC Lite verified in gbox and a theory checked: that the SC-BOX's 0.41 `volts` is the plan's setpoint,
not a reading.

**What was already known.** gbox had read the same repo on 2026-09-12 and built its SC Lite row and the `mv_pv`
dialect from it, so the session's first "new finding" (the HS Box plan writes `0.41 V`) was already in
`firmware-api.md` as an open question. New since then in that repo: pool failback, a fleet page, a probe for
unknown boxes, a 4028 short-read fix (gbox reads until close, so it never had that bug).

**The volts check, done without touching the miner.** A read of `/mcb/setting` could not settle it (the plan has
always said 0.41), so the day's own log answered instead: all 1778 rows read exactly 0.41 through 162, 184 and
221 W stretches and through samples under 50 W. The SC-BOX firmware reports no measured supply voltage at all.
Not yet checked during a board-absent episode.

**Pushback, and a restart that was not caused by a read.** The fans went to full at 21:55 and the owner suspected the
session's read, and his page refresh earlier. The session had sent nothing to the miner. The log showed a miner
restart (uptime to 13 s, reboot counter to 0), and every fan burst that day was a restart or a boot after a power
cut. Page loads only read; its three writes need a button and a confirm. Hang onsets were spread evenly against
the 5-minute syslog read. With the owner's approval, one timed read of each log (`/dbg/minersyslog`, then `/dbg/syslog`,
both between service polls, copies deleted after): the evening's four hangs sit among hundreds of "Auto addressing
failed" / "REINIT THIS CPB" lines, the controller losing its hashboard; the 18:36 and 21:55 restarts were the
supervisor restarting itself with no request logged and no power loss. The backend does not log `/dbg/` reads, so
the page is not cleared: the owner is closing every dashboard tab overnight as the test. Found on the way: the miner
posts its serial, MAC and LAN address to find.goldshell.com about hourly. The owner wants it blocked at his resolver.

**The capture.** the owner sent the developer the capture request; he published a full SC Lite capture. gbox's parsers
read every file unchanged. The session disagreed with two of his conclusions: that only the raw `Authorization`
form worked (only that form had been tried) and that `tempcontrol` drives the fan loop (a log taken with it on
cannot show that). He then ran both: Bearer works, and 60 s with `tempcontrol` off did not stop the loop. His
fan log also showed lone -150 board readings on a hashing board, which is why `absent_signature` stays off
until a model's own log earns it. The model row now reads 4 boards, 4 fans, `/dbg/` open, verified. Commit
`c0f22df` on branch `sclite-live`, 646 Python + 68 Node green; not merged, not pushed.

**Credit and a longer test.** the owner: credit him as MaVeTh; he says most of his work is MIT, perhaps not this
repo, and the owner chose to publish on that. MaVeTh then ran `tempcontrol` off for 10 minutes with a 75 C abort
(peak 70 C): the fan loop kept walking toward 85 C the whole time. What the flag does under heat is still open.

**Left open.** The `volts` label on the page still reads as a measurement; a relabel is 0.10.x work.

## 2026-09-22 afternoon, session AH (65231045): the tabs-closed night, how the page talks to the miner, and an unplugged internet

**Goal.** the owner: "pick up the Goldshell project. There are 2 sets of morning actions, left from 2 parallel
sessions" (AF and AG). Then: explain how the dashboard and the service interact, note it for the User Guide,
and run the pool-outage timing test with him pulling the switch's uplink.

**The tabs-closed night answered AG's question.** With every dashboard tab closed (the owner's word), the miner
still hung at 00:07 (port 4028 errors, restarts timed out, plug cycle at 00:16, hashing 90 s later) and
restarted itself silently at 06:58 (uptime reset, share counter from 840 to 11, `process_started` in the
miner log, no watchdog event). Page reads are not the cause. The standing power-cycle check found four
cycles since AF, each ending its settle gap early, none restarting a healthy booting miner.

**The minerlog.csv check (AE's ask) passed.** No duplicate rows across the 00:17 cold boot (0.9.1's
cursor-by-position held through a 2007 clock), and no pool user, URL or credential in the file. The
162 W state is still on (~167 W all night).

**How the page stays current.** Read from `app.js`, not measured: an open tab reads the miner directly
from the browser every 10 s (`dbg/minerinfo`, `dbg/icinfo`, and three slower endpoints once a minute),
and reads the service every 60 s for its status line and the history charts. So each tab is its own client
of the miner, and the one-request-at-a-time rule holds only inside a tab. The owner had two tabs open the
nights before: three uncoordinated clients. The owner asked for a "How it works inside" section, with
diagrams, in the User Guide to be written before the full release; it is in `docs/plan.md`.

**The outage test.** The agent could not stop the live service (Claude Code's auto-mode permission check
refused it, pid file and the owner's go notwithstanding), so the owner stopped it himself with a one-liner that reads
`gbox.pid`, then ran the read-only timing script. On the agent's own "unverified risk" note it read the
miner log once a minute instead of every 30 s. Asked whether the agent would keep working with the
internet down: no, the model runs remotely; the script runs alone on the LAN. The owner's keypresses each lagged
the cable by 30-40 s, which he reported, and the times below are corrected for it:

- `stratum_interrupted` about 2 minutes after the cable came out, `pool_not_responding` about 2.5.
- The hashrate figure froze at once. **About 8 minutes in, port 4028 went dead and the miner log went
  silent while the web API kept answering**, for 16 minutes, until the cable went back.
- About 15 s after reconnection the mining process restarted by itself and shares began at once.

**The finding that changed the design.** The 0.10.0 brief planned an upstream hold on the *stall* rule.
The test shows an ISP outage also reaches the *unreachable* rule: once port 4028 dies, the service's
board read fails exactly as in a hung miner, and today's code would soft-restart and then power-cycle a
miner that is only waiting for its pool (from code reading; the service was stopped for the test). The
signature that separates the two: in an outage the web API still answers and the newest log lines are pool
labels; in the real hangs the restart request timed out too. Added to the gate 1 brief.

**Left open.** Two "Accepted" lines the miner logged 8 minutes into the outage, unexplained. The service
was restarted from its Startup launcher and confirmed polling.

## 2026-09-22 late afternoon, session AI (3b2a6d0a): 0.10.0 gate 1 built, outage-proof watchdog

**The goal**, from the gate 1 brief written in session AF: "a proposal that's robust for things going
down unpredictably and coming back up in weird orders", because "the last thing I'm going to think about
in that situation is accessing the Gbox page and pressing Shut Down or Hold." The design rule: act only on
evidence that points at the miner itself; when an observation could mean the path, the power or the pool,
log once, wait, and spend nothing from the daily caps.

**Restated before code, and two corrections to the brief.** The agent restated goal, constraints and
done-when and the owner answered "go in that order" (A, then B, then C and E). The brief named a stale `main`
commit (AH had pushed since); the agent branched from the real one. It named its least-sure assumption up
front: B's signature for an ISP outage ("web API answering, newest log lines are pool lines") rests on one
measured outage.

**Tests first, each run against the old code.** Every part was written as scenarios before the fix, and
run on the unchanged code so each failure was the defect and not a missing function: 5 of 10 log-cursor
scenarios failed on 0.9.1, 4 of 6 pool scenarios restarted the miner, both "can't see" scenarios spent 6
restart attempts in 30 minutes. The ones that already passed stay as guards. Raw output is kept outside
the repo, in the gate's evidence folder.

**A. The log cursor is a place, not a time.** The cursor is now the index of the last line read, the
line count, and a hash of that line; the line's own text is never held, since it can carry the pool user.
The brief said a first read stops at the "run start"; the agent changed that to the process start only,
because the miner re-inits its board mid-run after a fault (4 inits against 2 starts in the incident
fixture) and the lines before a re-init are the ones that explain it. A line stamped in the future no
longer needs special handling: it cannot hide later lines when the cursor is not a time.

**B. The pool.** The timing risk the brief flagged was real: the log is read every 5 minutes and the pool
lines appear 2 to 2.5 minutes into an outage, so a stall verdict at 5 minutes could arrive before the
evidence. Rather than lengthen the stall window, a verdict now asks for one fresh read and waits at most
three polls for it. When port 4028 is dead the service still reads the log from the web page, and that
read doubles as the "web API answering" test. **A decision from the measurement:** the two unexplained
"Accepted" lines 8 minutes into AH's outage mean a log share line cannot end an episode; only the
accepted counter moving does. After 8 hours of one outage, one soft restart (the owner's decision in AF).

**C and E.** The power rung reads the meter first: a working miner (at or over 100 W) or no load (under
10 W, the owner's default) is not cycled. An unreachable miner is "can't see", nothing sent and nothing
counted, when the plug is silent too, the meter shows working power, or this PC's own LAN link is down;
the link test was added to the network module under its existing rules (no socket, no routing table, no
name lookup). The agent considered adding "under 10 W" to E and did not: that morning the miner had
answered HTTP while the plug read 2 W, so a low reading does not prove the controller has no power.

**Caught in the session.** The first full-suite run had 9 errors: tests that hand the poller a minimal
stand-in watchdog broke on the new hooks. The poller now uses a hook only if the watchdog has it. A test
the agent wrote for a "miner-first" start was wrong (the fixture's share counter never moves, so it tested
a stall) and was removed rather than bent to pass.

**Left open.** One reviewer pass at feature-complete (the policy default), in a fresh session. The residual
risks are written into the security notes: a pool blip read just before a genuine hang holds the watchdog
for up to 8 hours; one failed log read during an unreachable episode lets one unneeded restart through.
Unverified: whether the firmware's log ever ends mid-line, and whether a boot with no pool can look like a
missing hashboard. Nothing merged, pushed or deployed.

## 2026-09-22 evening, session AJ (d5579e54): the reviewer pass on 0.10.0 gate 1, and what it changed

**The goal**, from the owner: "run the reviewer pass on a61060b..bf065a6", and "show me the findings first"
before any fix. The review ran in a separate reviewer agent with fresh context, read-only, forbidden to touch
the miner or the live service.

**What the first review found.** No critical. One high, confirmed by reading the code: the watchdog took
any change of the accepted counter as "the pool is back", and a restart sets that counter to 0. So the one
restart allowed after 8 hours of an outage ended the outage in the watchdog's eyes, wiped the evidence the
restart itself produced, and let the stall rule restart again. The reviewer simulated 3 restarts in 72 h;
the test written for it showed 36, the daily cap every day. The existing test could not see it because its
counter stayed at 500 after the restart. Four mediums: one bump of the counter spent the pool evidence (the
measured outage logged two shares 8 minutes in); a service started after the log went quiet, about 8
minutes into an outage, looked back only 5 minutes and missed the pool lines; the "can't see" link test
assumes the miner is on this computer's own subnet; a failed sample now triggers a full log fetch.

**Decided with the owner.** The agent recommended fixing the high and the first two mediums before merge ("the
outage fix leaking restarts in exactly the situation gate 1 was built for"), checking that an older
config.json still loads, documenting the subnet limit, and deferring the rest to gate 2. The owner: "go with 1-5
as proposed". A fact from the outage measurement settled the design of the fix: the counter froze at 983
for the whole outage and, once the pool returned, restarted at 0 and rose every 10 to 40 seconds. So the
pool now counts as back only when the counter rises on two samples at least a minute apart, and a fall is
never a share. A service start reads 30 minutes of the log for pool evidence, never past the newest
process start, while the rows kept in minerlog.csv keep their 5 minutes. An older config with a low
`boot_watts` would have stopped the service from starting; the new setting's default now yields to it.

**The second review, of the fixes, in another fresh reviewer.** It found the wider look-back also ran
after the miner truncates its own log, replaying pool lines already spent (fixed: a genuine first read
only), and that a decimal `boot_watts` still failed (fixed). Its main point was a trade-off, not a bug:
a service restarted within 30 minutes of a pool blip that had already cleared reads the blip again and can
hold a genuinely hung miner for up to 8 hours. The agent recommended documenting it as a residual rather
than adding log-timing logic for a rare case; the owner chose that.

**Caught in the session.** A scripted insert rewrote every line ending of a test file (553/527 in
`git diff --numstat`); the file was restored and the test re-added with an edit. The first version of the
look-back fix widened it to the whole log whenever the new setting was absent; a parser test caught it.

**The subnet question became a design direction.** Asked where the service would run once the home network
has VLANs, the owner chose a hardened host inside the mining VLAN, possibly also a blockchain node: the
same-subnet case, so today's check needs no change. The agent pushed back on two points that follow from
it, and the owner added a third. They are open for a later session: the dashboard listens on the local machine
only and has no login, so reaching it from the Mac needs managed access (an SSH tunnel or authentication);
a node takes internet traffic by port forwarding, which makes it the likeliest way in, next to a miner and
a plug that protect nothing; and even on today's flat LAN, an open dashboard beside an unprotected miner
is a lateral-movement risk if any machine or IoT device is compromised.

**Verified.** Every fix came with a test that failed first. The full suite on the first fixes: 736 Python
tests in 18 modules, one at a time, and 68 Node, green. After the second round, the six affected modules
were re-run green. Nothing merged, pushed or deployed.

**Correction, written in session AK.** That line was true when written and stale an hour later: at the owner's
word ("merge it, push, tag v0.10.0 and restart the service") session AJ merged, pushed and tagged 0.10.0
and restarted the live service on it the same evening.

## 2026-09-22 night, session AK (79079c12): 0.10.1, the dashboard answers only to its own name

**The goal.** The brief from AJ: "Close two dashboard security holes and one watchdog residual found after
the 0.10.0 release, as 0.10.1." Both holes predate 0.10: no Host-header check, so DNS rebinding worked
(verified in AJ: a forged `Host: attacker.example:8765` got 200 from the live service); and
`/api/hold/release` took an empty POST with no JSON check. The residual is the service-restart variant of
the 8 h hold.

**The question that mattered.** The brief said to accept "the bind address". The agent asked what that
meant for a wildcard bind, since no browser ever sends `0.0.0.0`. The owner supplied the AJ discussion: the
bind address means `--bind` to the box's own LAN address, so the Mac can reach the dashboard; the other
route is an SSH tunnel, which arrives as localhost. The wildcard case never came up. The agent proposed
treating it as loopback-only with a warning, and dropped its own first idea of an `--allow-host` flag as
a feature, not a patch fix. The owner agreed. The agent also said plainly that a Host check stops rebinding
only, not a LAN device that can reach a `--bind` port directly, and put that in the security notes.

**What was built.** A request must carry exactly one Host header naming 127.0.0.1, localhost, [::1] or
the `--bind` address with the port, matched whole, or it gets 403 before any route runs. Hold release
needs JSON like every other write; app.js already sent `{}`. On a service's first read of the miner log, a
pool line is spent when share lines after it span a minute of log time. A test the agent wrote for a clock
set back to 2007 and forward again showed that looks like years of shares, so a step between shares that
goes back, or forward by more than 5 minutes, restarts the span. The measured outage (two shares 30 s
apart, then silence) is still held.

**The review found a hole older than both fixes.** The `reviewer` agent, in a fresh context, showed that
a refused POST (415, 413, 404) was answered without reading its body and the connection kept open, so the
body was parsed as the next request. A no-cors `text/plain` POST from any site, which needs no preflight,
could carry a complete JSON write: a hold with no expiry, the plug On, a junk token. It reproduced this
against a scratch server. 0.10.0 had the same flaw, and the agent's new security-notes text had claimed
cross-site writes were closed. Fixed: the connection closes after any request whose body was not read
whole, and chunked bodies are refused. A second pass by the same reviewer tried 17 variants and found
nothing a browser can reach. One low was left for later: duplicate Content-Length headers, which only a
raw client can send, and a raw client can already send any request directly.
An Origin check was considered and left out; with the connection fix it only guards a future route.

**The fix had a side effect, found by running the tests five times.** In the full run `test_server` had
one unexplained error. The agent stopped under the brief's three-fixes stop-loss on one file and asked.
The owner chose a test-only hardening and five runs. The traceback then showed the cause: on Windows, closing a
connection with its body unread sends a reset, which can destroy the 413 or 415 reply before the client
reads it. It hit the new tests first, then two tests from 0.10.0 that check exact status codes. The agent
said its own recommendation (tolerate the reset in the tests) had been wrong, because it would stop those
tests checking the API. The owner chose the server fix: read and drop a refused body up to 64 KB before closing,
and a 30-second socket timeout, which also closed the reviewer's "no read timeout" low.

A third reviewer pass found nothing above low. It corrected one doc claim: a stalled body costs 30 s, not
60, and the timeout is a gap between bytes, so a raw client sending a byte at a time is still not
bounded. It also raised an unverified risk that the timeout could cut off a large log download on a slow
direct `--bind` link. Both are written into the security notes.

**Verified.** Every fix came with a test that failed first. On the final code: `test_server` five times in
a row, 120 tests each, all green, some runs under the reviewer's parallel load (the load that had
produced the resets); `test_cli`, the other module that imports the server, green. The other 16 modules
and Node were green on `d0802c1`, and nothing they import changed since. Nothing merged, pushed or
deployed.

**Released, same session, 2026-09-23.** At the owner's word main was fast-forwarded, pushed and tagged
`v0.10.1`, and the live service restarted on it. Checked against the live service: a forged Host got 403
where 0.10.0 gave 200, and a blind text/plain hold release got 415. The first browser check failed for a
reason outside the code: the Chrome tools were connected only to the Mac's browser, so 127.0.0.1 was the
Mac. Once the owner connected this PC's Chrome, the dashboard loaded with every API call answered and the
page's own token hand-off accepted.

## 2026-09-23 afternoon, session AL (ad4a18b6): the Mac as the full console, designed

**The goal.** "Push it, then start the Mac access design." Asked what the Mac needed to do, the owner chose
everything, password buttons included, LAN only: "That dedicated management machine might not be physically
as accessible, so I want the Mac to be able to be the full remote management console for me."

**Scope moved three times, each by a fact.** the owner plans to move the service off the Windows PC to a
dedicated Linux box; his wall-meter readings (65 W and 37 W for two old laptops) against a ~2-3 W Raspberry
Pi settled that a 2013 Pi goes first. A second miner (an HS-BOX, Handshake or Blake2b-SC) arrives tomorrow,
so the controls redesign must be drawn for two miners. And the owner's wish for a phone glance at the stock
Goldshell page led to the question of how to administer an isolated miner later; the agent's answer was
three separate needs: push alerts for "is it hashing", a read-only glance page only if alerts leave a gap,
and pool or payout changes through the gbox box as a jump host. It flagged the payout address as the
highest-value target on the setup, since changing it breaks nothing visible, and proposed pinning it.
The owner set the order: console access, multi-miner design, controls redesign, then alerts with the pin.

**Approaches.** An SSH tunnel to the unchanged loopback service (chosen); the same plus a forward to the
miner's own web UI (later, once the miner is isolated, and only if the stock UI survives being opened as
localhost); a login inside gbox with a LAN bind (rejected by both: new authentication code in the service
that holds the plug, plain HTTP, a password form in place of an SSH key). The gbox key is tunnel-only; a
shell key for general administration is a separate line.

**The finding that shaped the build.** Reading the page showed every open dashboard polls the miner from
its own browser every 10 s. A Mac tab beside the PC tab doubles the load on firmware that crashes under
bursts, and the two browsers would overwrite each other's miner token at the service. The owner chose a lease:
one page per service polls; the newest page load wins; a returning page does not take a held lease, so it
does not jump between machines as each wakes. The owner's overnight habit (Mac asleep, lid shut) added two rules:
a hidden page stops polling and gives up the lease, and a launchd agent keeps the tunnel alive across sleep.

**Plugs.** The agent showed from `plug.py` and python-kasa's device list that the KP125M plugs the owner had
ordered speak only the encrypted protocol, which needs the TP-Link cloud login on the gbox box; the owner
cancelled them. A Tapo strip failed the same test. Shelly passes technically but failed the owner's reliability
bar on reviews; a research agent could not read Amazon ratings at all and said so rather than guess. Miner 2
gets the meterless HS105 that already drove the full restart ladder on hardware.

**Corrections, both the agent's.** It told the owner AES is not in the standard library; `gbox/aes.py` already
implements it, so the plug decision rests on the cloud login alone. It described the systemd unit as new
work; `scripts/install-linux.sh` already writes one.

**Built.** No code. Two dashboard bugs logged by the owner and queued for the controls redesign: the hold reason
stays in its box after the hold ends (fix: mirror the service's reason read-only while held, clear after);
and confirmation dialogs get "Sent" and "Confirmed" timestamps. The design spec was committed. A handoff and
a small visibility-probe page went to the transfer drive for a Mac session to run two sleep experiments.

**Deferred.** the owner reviews the spec tomorrow, then the implementation plan. The real-miner token test (two
browsers logged in at once) runs tomorrow with the owner present, before the build. Security review once, at
feature-complete.

## 2026-09-25 evening, session AM (dc599025): Miner 2 arrives, and the HS-BOX earns a table row

**The goal.** "scan my network for a new goldshell HS box. iT's running now", then, once it was found and
mining, "ensure you've added it to the device table".

**Found.** `gbox discover` found it on its first real use for a second miner: model string
`Goldshell-HSBox`, firmware 2.2.6, and it skipped the configured SC-BOX so the live watchdog was never
competed with. The owner gave the box and its HS105 plug router reservations; the box moved at once on a cable
re-plug, the plug still holds its old lease. The owner declined to bounce the plug's power to move it until the
box has run long enough to judge, and nothing needs the new address yet.

**Sources, and a correction from the owner.** The agent first took rated figures from a retailer listing (470 GH/s
at 130 W on Blake2B-Sia). The owner pointed to Goldshell's own BOX-series table: 540 GH/s at 145 W, 0.27 W/GH.
The help centre refuses automated fetches, so the row cites the page and says the owner read the figures. The
two-algorithm question (Handshake rates differently) is settled by rating the row on Sia, which the unit runs.
The owner's meter read 149 W at the wall on a 1200 W supply at about 12% load; the agent did not claim the
supply's loss, which nobody has measured.

**Tokenless first, then a login with the owner.** Board and fan counts came from port 4028 without a password.
The owner then ran a small read-only capture script in his own terminal (four GETs, no writes, pool and network
fields masked before the file was written) so the password never passed through the session. It settled
the `box` plan dialect, open `/dbg/`, one 16-chip board and a 70-80 C fan-target range. After 48 minutes
the unit averaged 99.6% of rated.

**The finding that changed the design.** The HS-BOX nests its presets per algorithm in `/mcb/setting`; the
clock code reads only the flat list every other model writes. Against this unit it would see no presets, cap
the clock below the unit's own preset, and start a change from the manual plan, which held the Handshake
settings while the unit mined Sia. Recorded in `docs/firmware-api.md` as a do-not-use; the fix belongs to
the controls work. The row itself changes nothing here: an unknown model took the same path.

**Built and verified.** The row in `gbox/models.py` and its mirror in `app.js`, with a test. Every Python
module and the 68 Node tests green, run one module at a time. No version bump: no log, CLI or API change.

**Left out.** The multi-miner service, plug config for Miner 2, and the clock-code fix.

**Later the same night (session AM continued).** A windstorm glitch at 17:45 dropped both miners; the SC-BOX came
back unaided and the watchdog correctly did nothing. The owner then told the agent this PC cannot power itself back on
(a two-switch manual start), so any outage that drops it leaves both miners unwatched. He put a Back-UPS 650 on the
PC, pull-tested it four times, installed PowerChute (hibernate 30 s after line loss), measured the PC at 110-130 W,
and moved the SC-BOX onto the same UPS under a gbox hold. The owner also moved a power strip by mistake at 22:45; the
watchdog recovered the SC-BOX from a powered-but-hung state by the full ladder, as designed.

**Findings that changed the plan.** The house has a Tesla Powerwall 3; its outage history matched both September PC
shutdowns to within 30 s, so the agent's earlier "loose GFCI connection" theory (its own inference, never the owner's)
was withdrawn. Tesla's cloud is useless in a real outage because the internet goes down with the grid, so the
grid-down trigger must be local: the UPS's own blip at each Powerwall takeover, or a local Powerwall read. The owner
decided the policy: on grid loss, stop both miners with their plugs left off and hibernate the PC, to save the
Powerwall for the house; backstop at about 17%. Not built.

**525 MHz.** 52.7 h at 525 showed zero steady-running hardware errors and only power-caused restarts; the owner judged
it happier than 550 and asked for a 72 h negative-proof run. The first start was invalidated within 35 minutes by
a supply-side dropout and a silent controller freeze, both out of clean running. The owner read the miner's syslog with
his password in his own window; it showed no errors before either event, which argues against the clock. The agent
had first argued that the syslog surviving meant no power loss, then found the log survives real power cuts and
withdrew it. The run restarted at 23:53; a supply swap is the test if it recurs.

## 2026-09-26 morning, session AN (bc5950a1): the hold reason fixed, and the HS-BOX read end to end

**The goal.** "pick up the goldshell project", then "push it, then do the hold-reason fix", with the HS-BOX
questions arriving in between: "look at the HS BOX log", "from 22:00 onwards till it lost power", and "see if
there is any leftover prior user info on the HS BOX".

**The overnight check first.** No power cycle since the last session, so the standing check had nothing to
read; the 525 MHz run had gone nine hours with no process restart, no new hardware errors and no rejects.

**The hold "why" box.** Built to the shape the owner chose in session AL: while the service reports a hold, the box
shows the service's stored reason, read-only, so every browser shows the same reminder; when the hold ends by
any route it clears and is editable again. Without a service reading the box is left alone, so a failed fetch
cannot wipe it, and the poll never rewrites an unchanged value, so typing survives it. A pure function carries
the logic so Node can test it. A browser-checker subagent drove it against a scratch service and the fake miner;
the service's own event log then showed the hold had ended by auto-lift just before the checker pressed Release,
so the report was corrected to say so. A reviewer pass found nothing above LOW. It noted three things: a stale
60-second tick can briefly show the reason again; pressing Hold while held carries the old reason forward; an
empty read-only box still reads "why (optional)". Merged without a version bump at the owner's choice, because a bump
would leave the live service reporting the old version until a restart, and a restart would end the 72-hour run.

**The HS-BOX went dark.** The first look for its log found the miner unreachable and its plug's relay open.
The agent did not switch it back on and asked instead: an old Kasa lighting schedule had turned it off. The owner
disabled the schedule. The miner's own log, read with the owner's password in his own window and analysed by a
scanner subagent, put the cut at 06:30. On this unit a hard power cut looks the same whether a plug does it or a
hand does: the controller logs that it lost the hashboard, then goes silent. The scanner called that a brownout;
the agent corrected it. The HS-BOX showed nothing at either of the SC-BOX's night events, which supports a cause
local to the SC-BOX. Its log survives power loss, like the SC-BOX's. It threw 52 hardware errors in its first 15
minutes after the 3.5-hour cold stop, against 4 and 5 after short outages. That points to cold-board warm-up
errors, but it is inferred from three data points and is not proven.

**Leftovers.** A second script read the settings and both logs. It showed real values only in the owner's window and
wrote the agent only fingerprints: length, a short hash and first-seen time. There was no previous owner's pool,
Wi-Fi (the unit has no Wi-Fi hardware) or static network setting, and no pool identity older than the owner's own
setup. The logs do keep pool passwords in plain text across power loss, which matters only at a future handover.

**Left out.** The reviewer's LOW findings as follow-ups; HS-BOX plug schedules as a possible gbox warning (the
plug protocol can read them), noted as an idea only.

**Later the same session: what a seller leaves behind.** the owner asked for "a note ... called something like
Goldshell Miner Security and Privacy Weaknesses, and record what's left that should be erased before selling
a unit". The agent found `docs/security-notes.md` already held most of the evidence, so the new
`docs/security-and-privacy-weaknesses.md` became the owner's summary plus a checklist. It says what can be
cleared on the unit (pools), what cannot (saved Wi-Fi networks, which even a factory reset kept on the SC-BOX,
and both logs), and what to change off the unit instead (the Wi-Fi password, a real pool password, the Kasa
plug's account). Three open questions are left open, not answered: whether a factory reset clears the logs,
whether the HS-BOX's earliest lines really hold nothing, and whether a new web password changes the shared token.
Writing it exposed one overstatement: the agent had told the owner the HS-BOX logs held "no trace" of a previous
owner, when a pattern search that finds nothing proves less than that. The doc says so.

## 2026-09-27, session AO (acb66fad): the HS-BOX goes dark at 06:30 again

Investigation only; no code in the repo changed.

**The ask.** "check the HS BOX log. When did it go down? I cleared the schedule in the Kasa app but some other app
must have turned it off. I powered it on manually."

**When.** The miner's open API only gives time since the last start (10:53:57, when the owner switched it on). The
off time needed the miner's own log, so the owner ran session AN's read-only script in his own window. The log writes a
line every 5 seconds and stops at 06:29:57, with the last accepted share at 06:29:42 and no error first: a power
cut at 06:30, down about 4 h 24 min. The owner's pool graphs suggested 06:40. The agent held to 06:30: a pool
estimates hashrate from shares averaged over a window, so a drop shows up a bucket late.

**Where from.** The plug held no rules at all: schedule, countdown and away mode empty. The agent first read that
as an outside command and listed cloud automations and LAN devices. The owner ruled them out one by one: no Alexa
knowledge of the plug, no Smart Actions, no IFTTT, Google Home, HomeKit or SmartThings, and his second phone's
Kasa app is not signed in. gbox itself was ruled out from its own event log. Then the owner supplied the fact that
settled the direction: 06:30 was his own rule, set months ago to switch off a UV lamp run overnight in the
basement against mildew, and deleted midday on 09-26. The lead hypothesis became a deleted rule that still fires
from somewhere. It is inferred, not proven.

**Pushback.** the owner said the plug was "just a dumb relay controlled by the API". The agent disagreed with evidence
read from the plug: it answers with its own rule table, keeps its own clock and time zone, and holds its own
connection to TP-Link's cloud, which is how the app reaches it over mobile data.

**Built outside the repo.** A read-only watcher, run once by a Windows scheduled task from 06:15 to 06:40 on
09-28, logs the plug's relay, uptime, rule lists and cloud link and the miner's uptime every 15 seconds, then
deletes its own task. It was tested for 45 seconds before being scheduled.

**Deferred.** A new page, `docs/kasa-plugs.md`, on how this plug series works, with the 06:30 story as its worked
example. The owner chose a separate page over a section in `power-cycle.md`. It waits for the 09-28 result so the
story has its real ending.

## 2026-09-27 evening, session AP (904acbc5): the miner's own doing gets a line (0.10.2)

**The ask.** It began as the standing power-cycle check owed from AO. Cycle #3 on 09-26 was clean: the unit was
hashing 18 s into its new uptime. But the uptime column showed three more restarts that nothing had recorded,
each back within a minute, too quick for the watchdog's two-minute rule. Then the owner: "the fans surged up at 09:12
today. Can you find out why? Maybe we need a new marker for another kind of event." The surge was the firmware's
boot ramp after one of those silent reboots: 4,380 RPM at 11 s of uptime, back to 1,260 in 15 minutes. The owner:
"build the restart marker, do the fans high, too. This might help friends with other models, so make it as
device-independent as you can." Midway he added the clock-change marker above the 24-hour hashrate chart, "an
omission", and asked for other inconsistencies between the 1-day and 3-day charts.

**Device independence.** The restart rule reads only cgminer's uptime, which every model reports. It compares
the implied start time, not the uptime, so a restart behind a long outage is still caught. The fan rule judges
each fan against its own settled speed in the current run rather than a rated maximum, because most models in
the table have none.

**The finding that changed the design.** Before any tests were written, the agent replayed the whole log since
09-05 through the draft rules. All six fan surges it flagged came within a minute of a clock or fan-target change
from the page, with no uptime reset: a settings change ramps the fans exactly like a boot. So a "run" for the fan
rule now starts at a restart or at such a line. The same replay found two "restarts" that were really gbox itself
starting after being off, and the wording now says so.

**Review.** An adversarial reviewer found real defects, all fixed with tests:
- a clock word above the plot could hide a P power-cycle mark for an hour or more
- a fan hunting around the threshold wrote 60 lines an hour
- a forward step of the PC's clock read as a restart
- an unwritable event log could stop the poller thread

The agent overruled one suggestion. A soft restart whose request timed out stays a cause, ranked last, because
it may still have reached the miner; otherwise six restarts in this log would have been called the miner's own.

**Built and shipped.** 0.10.2: `gbox/markers.py`, R and F glyphs, settings changes drawn as their word ("clock
525") on the 24-hour charts, keys and Terms updated. Final replay: 71 restarts, 15 the miner's own, no false fan
line in 22 days. Full suite 813 OK (947 s, slow because the machine was near its memory commit limit). Merged,
pushed, tagged v0.10.2, service restarted at the owner's word.

**Left for later.** A clock panel on the 24-hour hashrate chart, the gap the chart audit rated most confusing;
board-reset bars on the hashrate and watts charts; a "fan stopped" marker; fans beyond the two columns log.csv
carries.

**Later the same evening: 0.10.3.** the owner: "add the clock panel to the 24-hour hashrate chart". The panel is the
three-day chart's, built by one shared function so the two cannot drift apart. `niceMax` moved into the data layer
so the panel could be unit-tested. The page change went live on merge, and a browser-checker confirmed the panel,
its tooltip and the unchanged three-day chart. The service was not restarted at first, because the Python code is
identical apart from the version string. The page then showed 0.10.3 beside the service's 0.10.2, so the owner had it
restarted and 0.10.3 pushed and tagged.

**Wishlist.** the owner asked for a "% of factory clock" right-hand axis on the clock panel. It went into `docs/plan.md`'s
deferred table, not the code, because the model table records no clock for any model. The owner confirmed the SC-BOX's
725 MHz, the clock it ran after a factory reset, as the 100% mark, and the other models' figures are to come from
their owners. What caused the three silent reboots is still unknown; the miner's own log was not read for them.

## 2026-09-27 late evening, session AQ (9e8e8d86): a line for a fan that stops (0.10.4)

The owner: "push it. add the 'fan stopped' marker, then stop for the evening." The push was session AP's evolution
entry. Of the chart and marker items left open, the agent recommended this one first, because it is the only one
that catches a hardware fault; the others are presentation.

**The gap.** The fans-high rule judges only fans that are turning, so a fan at 0 RPM never reaches it. Nothing in
gbox would have said a word about a dead fan, and on an air-cooled box that is the fault that cooks a board.

**Checked before building.** In 61,219 hashing samples since 09-05 neither fan read 0, and the lowest reading was
1,140 RPM. So the line sits at 300 RPM, far from anything seen in normal running, and it needs no settle window: the
firmware starts its fans near full speed, so a fan at 0 is wrong at any uptime.

**The rule.** A fan under 300 RPM on two hashing polls in a row writes `fans: fanN stopped while hashing`, with
the other fan's speed and the board temperature. When it turns again, a second line says after how long. Three
choices keep it quiet when nothing is wrong:
- Only a fan seen turning since the service started is judged, so a one-fan model's empty second column is silent.
- The miner must be hashing. The known cold-start failure spins the fans down with the hashboard dead, and that
  is the watchdog's business, not this line's.
- The episode lasts until the fan turns again, across restarts and outages, so a fan that stays dead writes one
  line, not one per boot.

**Verified.** 11 new Python tests and one page test; with the rule switched off, the six that expect a line fail.
A replay of all 62,918 rows of the real log wrote no stopped line and the same 71 restarts as before. On the page
it is the F marker ("fans running high, or a fan stopped"), the words "fan stopped" on the three-day chart, and a
Terms entry.

**Review.** A reviewer agent reproduced two real defects, both fixed with tests: a fan flickering between 0 and
1,200 RPM wrote a pair of lines every three polls (now two good readings end an episode, and a new one waits
the same 30-minute re-arm as fans-high); and a NaN reading counted as low, then raised while the line was being
formatted, so the fan was marked stopped with no line. A third fix came from the same review: readings under 300
RPM no longer enter the fans-high baseline, where a stalling fan would drag the median down and its recovery would
read as "high". Three gaps were documented in the module rather than fixed tonight: the memory of which fans have
turned is lost when the service restarts, so a fan already dead at start is never judged; a firmware that stops
hashing when a fan dies would hide it from this rule (nobody here knows whether Goldshell's does); and a fan
reported as missing rather than 0 is not caught. The first is the one worth fixing, by seeding from the model
table's fan count.

**Next morning, 09-28: the 06:30 answer and `docs/kasa-plugs.md`.** the owner: "Miner is off. Have a look! What can we
learn?" The read-only watcher set in session AO had read the HS105 every 15 seconds. Every rule list stayed empty
and the next action stayed "none" up to 06:29:46; at 06:30:02 the relay was off and the plug kept answering. So
the command came from outside the plug, at the minute of the UV-lamp rule the owner deleted on 09-26. The agent named a
rule surviving in TP-Link's cloud as the likeliest source and said it could not be proven from the plug. The owner
proposed removing the plug, since the HS-BOX "just works" and gbox has no watchdog on it; the agent agreed, on the
grounds that the plug was the only recorded cause of HS-BOX downtime (about 11 hours over three mornings) and did
nothing for its reliability. The owner plugged the miner into the wall; it was hashing again at 09:32 (read from its
4028 API). The doc the owner asked for in AO followed, in the repo's doc register rather than his personal voice: how a
Kasa plug takes commands (LAN, cloud, its own schedules), the read-only commands that show what it holds, advice
for a plug that powers a miner, and the three mornings as the worked example. One oddity went in as a caution:
the plug's `on_time` reset at 00:01 without the relay switching.

## 2026-09-29, session AR (4c7ba010): the 72-hour run at 525 MHz, and why not 500

The 72-hour negative-proof run at 525 MHz ended at 23:53 on 09-28. The bar the owner had set was 72 hours with no
restart of the miner's own making and no hardware errors in steady running. A scanner agent read the log. The run
failed on the first half and passed the second: four restarts with nothing outside the miner to explain them
(three silent self-restarts, two of them 17 minutes apart on 09-26, and one hang that ended in a watchdog power
cycle), against zero hardware errors and zero bad nonces over the whole 72 hours, boot minutes included. The
miner has run clean since 09-27 09:10, 52 hours when read. The scanner also reported a repeated header row at the
end of the log; the agent checked it before repeating it, and it was not there.

The agent's reading: a clock that is too high shows up as errors climbing before a failure, and there were none
before any of the four restarts, so the run does not point at 525. It recommended restarting the 72-hour count
from the last restart. The owner agreed and added the decision that mattered: "I'm not seeing yet a reason to want to
step down to 500 and give up even more hashrate to possibly reduce the small remaining downtime." The agent
checked the numbers behind that rather than just agreeing. The step from 550 to 525 had cost 4.3 % of hashrate,
and a step to 500 would cost about as much again, all the time, to win back downtime that was about 0.35 % of
the run. On the comparison with 550 it pushed back in part: 525 is better on errors and on the longest clean run
(52 hours against 44), but its restart rate (about 1.3 a day) is level with where 550 had settled by 09-21 (about
1 a day). Both findings point the same way as an earlier session's: the hangs are probably not the clock.

The new count ends 09-30 09:10.

**Same session: 0.10.5, a fan dead at start gets judged.** the owner: "push it, then do option 1", the first of the
three gaps the 0.10.4 review had documented. The "fan stopped" rule judged only fans it had seen turning since
the service started, and that memory died with the process, so a fan already dead when the service restarted was
never judged. The reviewer's suggested fix was taken: the poller now hands the rule the model table's fan count,
and the fans it names are judged from the first poll. An unknown model keeps the old rule, so a one-fan unit whose
second column reads 0 stays quiet. Saving the seen-turning set to disk was considered and dropped: a new state
file, and it would still miss a fan dead since the very first start. Verified: each new test failed with the
change removed and passed with it; the full suite ran 833 OK; and the whole SC-BOX log (67,643 rows) replayed
through old and new rules wrote the same 85 lines and no stopped line. A reviewer agent found no defect, but two
guards the tests did not pin (a zero or negative count, a boolean count); the tests were tightened until removing
either guard failed them. It also named a real consequence, now in the docstring: a fan that stays dead writes
one line per service start, where the old rule wrote none. And it asked whether the HS-BOX, whose fans follow a
temperature target, could idle under the 300 RPM line; one read of its API showed 1,260 RPM on both fans at its
low end, so the threshold stayed.

## 2026-09-29 evening, session AS (ece3e0f5): a status check at 60 hours

The owner: "pick up the gbox project". First, a line the AR entry left out: 0.10.5 was merged, pushed, tagged and
deployed at the owner's word at 15:15 the same day, and the service came back reporting two rated fans.

The session read the live service rather than the checkpoint: 0.10.5 running, no power cycle since the last
session, and the fresh 72-hour count at 525 MHz clean at 60.75 hours, with no miner restart and no hardware
error in 7,282 samples. The agent recommended not starting the queued chart work that night, because it is a
design conversation and the morning's pass or fail may change what the charts need to show; a failed run would
make restart bars on the hashrate chart the first thing to read. The owner agreed and stopped the session there.

## 2026-09-30, session AT (dce5c1be): the fresh 72 hours at 525 MHz pass

The owner: "pick up the gbox project. check uptime study". The count had ended at 09:10 that morning; the session read
the log at 11:10. The miner's own uptime counter stood at 74 hours, which matches the 09-27 09:10 start, so nothing
had rebooted it unseen. Every poll since then was a good one, one every 30 seconds with no gap, the 0.10.5 service
restart the day before included. There was no uptime reset, no hardware error and no bad nonce, the clock read 525
on every sample, and 8 shares were rejected against about 10,200 accepted. The average was 671 GH/s at 158 W. By
the bar the owner set, a pass.

The agent reported it with a limit attached rather than as proof. This is one clean run, and the longest on
record, but the run before it at the same clock restarted four times, so 525 has had four restarts in six days.
The pass shows 525 can run three days clean; it does not show the restarts are gone. Nothing needs to change
for that, but the next few days are still worth watching.

**Same session: 0.11.0, the uptime section.** The next item on the list was two chart gaps from the 09-27
audit: board-reset bars on the hashrate and watts charts, and worst-half-hour facts beyond the errors chart.
The agent recommended dropping both, with the numbers behind it: there had been no board reset in seven days at
525, and the alarm bands already mark one. The real gap was a question the page could not answer, the one the
runs kept asking: is the miner restarting itself, and how often? Every "resets" figure on the page meant board
resets. Answering it that morning had taken a command over the raw log. The owner: "build the uptime strip. Should
be at least a week, maybe 8 days to have a 1-day overlap with a rolling week. mock it up first, please."

**The finding that made a cause possible.** Reading each restart against the plug's watts while the miner was
down split them cleanly. The two power losses (the windstorm on 09-25 and a dropout the same night) read 2.6 and
4.4 W, so the controller was off. The five restarts and hangs of the miner's own read 14 to 27 W: the controller
was alive and only the hashboard had stopped. So the page can say "power lost" or "restarted by itself" without
knowing the backstory. It rests on seven events, so every table row shows the watts it was decided on.

**A second finding that changed the design.** At 25 MB, log rotation carries only 72 hours into the new file.
The log was at 18 MB and growing 0.92 MB a day, so the next rotation, around 10-08, would have cut an 8-day
section to 3. Raising the carry to 192 hours keeps it whole; the carried file starts near 7.5 MB and the next
rotation comes about 19 days later. A separate restarts file that never rotates was the alternative, and it was
not worth a new state file for an 8-day window.

The mockup was built from the SC-BOX's real eleven restarts and published as a page for the owner to see. He decided
the open questions: "counts over rolling 7 days, 8th day is for overlap context", the carry raised, the section
under the 24-hour hashrate chart, a new endpoint and a minor bump. "Mockup looks good. Do it." Then he went to
bed and asked for everything to be saved whenever the session stopped. The agent kept merge, push, tag and the
service restart for his word in the morning.

**Built.** `gbox/uptime.py` finds a restart as a fall in the miner's uptime counter, or its implied start moving
forward across an outage or a sampling gap, and gives each one cause, first match wins: you (by hand or your
schedule), power lost ahead of the plug, the watchdog acting (hung, or power if the plug read under 8 W before its
first power action, because a cycle's own off period reads 0 W), not seen, then the watts. `/api/uptime` serves
it, and the page draws four facts, a timeline with a mark per restart (filled for the miner's doing), the shaded
context day, and the table. One plan changed on measurement. Sharing the charts' parsed log between all readers
would have held about 180 MB in a service on a PC that has hit its memory limit before, so the uptime record got
its own six-column reader instead: 0.74 s and about 10 MB, freed after each call. Replaying the real log
reproduced the mockup's eleven restarts and their causes exactly.

**Review.** A reviewer agent's first verdict was "do not merge". The worst finding was that the log's stamps are
naive local time, and the module sorted rows by them. At the clocks going back on 11-01, the repeated hour would
have interleaved into about 120 false restarts on the page for eight days. Also, a scheduled night off counted as
a hang, the miner's own fault, and the page's own Cycle button counted as a power loss. All were fixed with tests,
and each new test fails with its fix removed. The reviewer's suspicion about saved configs did not hold for
The owner's own: his config has no log block, so the new default applies. The page now says when the log holds less
than the window. The agent suspected that the restart line written by the markers module had the same
daylight-saving hazard, and checked before writing it down. It does not: that module judges on the PC's epoch
clock, not on the log's stamps.

A second reviewer, checking only the fixes, found two of them incomplete. The spring-forward fix held only for a
run over an hour old. And making the schedule "you" meant that a scheduled night off landing in the middle of a
hang the watchdog was already working would hide the hang. Both were fixed with tests that fail without the fix.
A jump in the stamps, with nothing failed and the uptime only a poll further on, is now read as the PC's clock at
any run age. A switch counts as yours only if it came before the watchdog's first action. The replay of the real
log was unchanged by both rounds. The agent then stopped fixing, by the session rule that a file fixed a third
time calls for a fresh look rather than a fourth round. What is left is written down: a fall-back hour can still
draw an event line from the wrong pass, and a restart hidden behind a backward clock step inside a gbox-off gap
is not seen. Both are rare and named in STATUS.

That evening (10-01, about 21:00) the owner read the summary and said "merge, push, tag." The branch was merged, pushed and tagged
v0.11.0. The service restart was not part of that word, so the live service stayed on 0.10.5 until the next
session; the new section stays hidden until then, because the old service has no `/api/uptime`.

## 2026-10-02 evening, session AU (3fe2ac0c): 0.11.0 goes live

The owner opened with "pick up gbox", and then, on the three next steps from the checkpoint, "go ahead, all three".
Nothing had happened between sessions: no power cycle in `events.log` since 09-26, and the miner was still on the
run that started 09-27 09:10, 132 hours at 525 with no hardware errors. The live service was stopped through the
pid-file stop script (a dry run first, then the stop, exit 0) and restarted from the Startup launcher at 21:44.
`/api/health` reported 0.11.0 with samples advancing and no errors, and `/api/uptime` answered 200. A browser-checker
agent loaded the dashboard: the header shows 0.11.0 with no version mismatch, and the "Uptime over 8 days" section
sits below the hashrate chart (current run 132.6 h, the longest in the window; 8 restarts in 7 days, 5 the miner's
own and 3 power; 99.6 % hashing). The fans chart still draws. The agent could not see console errors from the page
load, only messages logged after it attached, so that one point is unchecked. The merged worktree and branch were
removed.

Later that evening the owner said a friend's clock, voltage and fan-curve tuner, which reuses some of this project's
code, is now installed on another machine and points at the same SC-BOX. He will run it by hand the next day while
watching. The agent's main point was that gbox's logging polls the miner too, so it has to be stopped entirely for a
tuning session, not just have its watchdog switched off. Otherwise two programs would talk to the firmware at once,
which this project's one-request rule exists to prevent. The watchdog would also read the tuner's own restarts as
faults. Also suggested: record a baseline before tuning, find out whether the tuner's settings survive a power cycle,
and give any new setting a fresh 72-hour run under gbox.

## 2026-10-03 evening, session AV (27f96163): does the voltage setting do anything?

The owner opened with "pick up the gbox project". The friend's tuner had not run, the service had not been stopped, and
the miner was 156 hours into its run at 525 MHz with no hardware errors. His question was whether this gbox can
execute `gbox plan 550 --volts 0.42`. It can: the `--volts` option has been in the CLI all along. Reading the code
turned up three things worth saying before he used it. The clock is range-checked but the voltage is not, so any
number typed is sent as written. No test exercises the voltage path. And on the SC-BOX the `volts` value gbox logs
is the setpoint echoed back, not a measurement, so the only independent evidence of an effect is the plug's watts.
The agent offered to add a guard first. The owner declined: "with no guardrails", and he changed one thing at a time by
keeping the clock at 525. He named three checks: `tvout:0.420000` in the miner's own log, a 0.42 echo on port 4028,
and a watts rise on the plug.

The service never stores the miner's log text, only a classified label, so the first check needed a raw read. The
agent wrote a small read-only script outside the repo that sends one log request and prints only the two
settings-applied lines. While testing it the agent found that the config holds a stored password, which corrected
its own earlier statement that no credential was on disk; it said so, and ran the read only at the owner's word.

The owner ran the change to 0.42 at 21:28. The miner's log showed the setting applied, port 4028 echoed 0.42 from the
next sample, and `minerlog.csv` recorded `settings_applied`. The plug rose 4 W, and the agent first reported all
three checks as met. That was wrong, and the next reads showed why: applying a plan restarts the fan controller,
the fans ran at 4,300 rpm for 11 minutes, and the rise was the fans. Once they settled, 27 minutes at 0.42 averaged
157.63 W against 157.71 W in the two hours before, with the board at the same temperature and the hashrate inside
its noise. No restart, no hardware errors. A one-step voltage change that reached the chips should be worth several
watts (the agent's estimate, not a measurement), and the plug resolves a tenth of one.

The owner then asked for 0.43, which the agent sent at 22:09 and confirmed the same way. Ten minutes in, the same shape:
a fan spike, and watts already back under 157 W with the fans still above normal. He asked for checks at 15 and 30
minutes with a return to 0.41 on trouble, and the agent wrote down what trouble means before he went to bed: a
hardware error, a restart, a bad sample, the board at 70 C, the hottest chip at 85 C, falling hashrate or climbing
rejects. A watts rise alone is the thing being looked for, not trouble. Otherwise 0.43 stays overnight, with only
the watchdog watching, which does not touch voltage.

Open: whether the setpoint moves the board's supply at all on this unit. Nothing was changed in the code. The
unguarded `--volts` and its missing tests stay as they are, by the owner's choice for tonight.

Addendum, 22:40. Both night checks passed with no trigger, so 0.43 stays on overnight as the owner asked. Fifteen settled
minutes at 0.43 averaged 157.65 W, against 157.63 W at 0.42 and 157.71 W at 0.41, with the board at the same
temperature each time: three setpoints, one wall draw. The firmware logs and echoes each new value, and nothing the
plug can measure follows it.

Addendum, 2026-10-04 evening, same session. The night at 0.43 was clean: 18 hours, no hardware errors, no restart,
157.4 W. The owner asked for an internet search on a safe voltage for this model. It found none: no vendor figure, no
chip data, and forum reports for a sister model that ranged from "nothing changed" to a factory reset, with no
damage reported and no limit named. One read of the unit's own preset list showed the firmware ships a single
voltage, 0.41 at the full 725 MHz clock, so there is no vendor range to lean on. The agent recommended going back
to 0.41, since the higher setpoints had bought nothing measurable.

The owner chose the opposite direction: 0.44, then the clock from 525 to 550 once the fans had settled. The agent sent
both. At 0.44 the wall draw was again unchanged, the fourth setpoint with the same reading. The 525 run ended clean
after 179 hours. At 550 the unit drew 165.3 W against 157.4 W and hashed about 4 percent faster, with the same
energy per hash. It also ran warmer: the board averaged 66 C and touched 69, the hottest chip touched 82, and the
fans stayed near their slow speed although the board sat above the fan target. The agent reported the thin margins
and asked what to do if a line were crossed, rather than deciding alone; that question is still open. One logging
gap turned up: the service wrote no fans-high line for the spike that followed the clock change, three minutes
after the previous spike had ended.

The owner then had the service stopped so a friend's test script on another machine could run clock and voltage
settings against the same miner, the arrangement planned two days earlier. The stop went through the pid-file
script, dry run first. An hour later the miner's own log showed what the test had done: four writes, all at the
0.44 setpoint, the clock to 525 once and back to 550, and no restart of the miner (its uptime counter matched the
wall clock across the gap). The test had already left the unit at 550 and 0.44, which is what the owner asked to be
restored, so the agent sent nothing and avoided one more fan spike. The service was restarted from the Startup
launcher and verified sampling. The unit soaks overnight at 550 MHz with the 0.44 setpoint, watchdog on.

Addendum, 2026-10-04 late evening. The owner asked to "pull the logs and fit them into the data we have". The agent
read that as the miner's own log for the 73 minutes the service was off, and said so, since the other machine's
script output is out of its reach. The miner's log covered the whole gap. The service's classifier found the four
settings writes and no fault of any kind, shares arrived at the usual rate, and the five-second temperature lines
gave a per-phase picture the service's data lacked. They also showed the hottest chip's single-reading peak
climbing through the evening at 550 MHz, 82 then 84 then 85 C, while its five-minute level held near 77. Nothing
was written into `log.csv`: back-filling a file the live service appends to was judged not worth the risk, so the
gap record lives in the status file.

The 85 was one of the lines the agent had named, and no instruction covered it, so it asked. The owner authorized a step
back to 525 MHz on heat, and asked whether that could be done "without burning tokens". It could: a small script
outside the repo, run as its own hidden process, reads only the service's log once a minute and sends the one
clock command if the hottest chip's five-minute level reaches 85 C or the board reads 70 C twice running. It acts
once, never touches voltage, ignores anything before its own start, and stops by itself after fourteen hours. It
was tested in dry-run mode on seven made-up logs and the real one before launch. The agent turned "the board
reaches 70" into two consecutive readings and told the owner it had. The real send from inside the script was not
exercised.

Addendum, 2026-10-05 morning, same session. The first night at 550 MHz with the 0.44 setpoint was clean: twelve
hours, no hardware errors, no restart, no rejected share, 165 W, and the heat guard never acted. The owner asked for the
comparison the agent had offered, against the same clock in September. Over ten days at 550 MHz and 0.41 the log
holds 227 hardware errors and 43 restarts of every cause, at 178 W on average; over the ten days at 525 MHz that
followed, one error and ten restarts at 158 W; over the new fourteen hours, none of either, at the old run's
hashrate and 13 W less. The agent's reading was deliberately narrow. The old run had clean stretches as long as 33
hours, so fourteen prove nothing yet. The high-power state the old run spent most of its time in vanished at the
move to 525, a week before any voltage change, for a reason nobody has found, so the setpoint cannot be credited
for the lower draw. Only 72 hours at 550 and 0.41 again would separate the voltage from everything else that has
changed. The pass also caught the agent out: it had said that morning that brief chip readings of 85 C were new at
550, and the full log showed them on 9 percent of readings at 525 as well. It corrected that in the same report.

The owner asked for the heat guard to stay for the rest of the soak. The agent replaced it with a 72-hour one rather
than run two, so the step-down can only be sent once. Its first try at stopping the old one checked the command
line by text and was refused by the owner's hook against stopping a process chosen by a pattern; it stopped it by
the pid it had launched instead, after matching the start time.

Addendum, 2026-10-05 evening, same session. At 22 hours the soak at 550 MHz was still clean on hardware, but the
rejected-share count had risen by five in one day after a night with none, a rate about three times that of the
earlier periods. The agent reported it as a number drifting the wrong way, said five events could not be called a
trend, and offered one read of the miner's log to settle the cause instead of guessing. The owner took the offer. Every
reject line in the log carried the same reason, a stale share for the previous block, and each sat in the same
second as the miner being handed new work. That is pool timing and block-arrival luck, not the chips, which fits
the hardware-error and bad-nonce counters staying at zero. A side finding: the service's unnamed `other` rows in
`minerlog.csv` are these same lines, so a label for stale shares would name them. Not built; nobody asked.

Addendum, 2026-10-05 18:15, same session. The owner asked for the stale-share finding to become a feature: "build in
stale shares indication, in a way a human would find easy to notice and comprehend", designed by a separate session
on the strongest model, with a prototype page, for him to evaluate and decide in the next session. The agent wrote
a brief from the delegation template and dispatched it: the outcome wanted, the files to read in order, the facts
already established (the reject reason, the measured rates, the five timestamps, and that an agent had itself
misread the cluster as a warning sign before checking), nine required sections including a list of decisions that
are the owner's to make, and four scenarios the prototype had to show. The session was fenced off from the repository,
the miner and every running process, and given a directory outside the repo to write in.

It returned in eight minutes with a design document, a standalone prototype with five scenarios, an evidence file
and a private page for the prototype. In outline: two new classifier labels, one for the known stale reason and
one explicit bucket for any other reason or none; the Shares tile says in words what the rejects were; only a
non-stale reject gets colour, an event line and a chart marker; a normal day adds no colour and no marker; shape
and words carry the state because the page's own green and amber are hard to tell apart for some readers. Six
decisions are put to the owner. The dispatching session checked only that the files exist, the prototype holds no
external reference or address, and the repository is untouched; it did not review the design, on purpose, since
the review is the owner's and a fresh session's. Nothing is built.

## 2026-10-06 evening, session AW (e214b60b): the controller freezes at full power, and the watchdog waits

The goal in the owner's words: "pick up gbox". The planned work was his review of the stale-share design. The agent
read the checkpoint, then the live state, and found the miner had been invisible to the service since 01:31 that
morning, nineteen hours earlier, while the smart plug went on reading the full 165 W. It reported that before
anything else and the design review did not start.

The owner's first question was the right one: "Why no power cycle to get it back?" The agent read the watchdog rule
instead of answering from memory. Since 0.10.0, an unreachable miner whose plug reads working power is treated as
"the path is down, not the miner": nothing is sent, nothing is counted, one event line is written when the hold
begins, and the hold has no time limit. The rule was written for the case where the computer or the LAN is cut
off from a healthy miner. It does not cover this case, and the agent said so plainly: the plug answered and the
computer's own LAN link was up, so the path was fine.

Findings, in the order they were made. The miner did not answer a ping and had no ARP entry at its address, so it
was not only the mining API port. The agent offered three causes it could not tell apart from the computer: a
changed address, a hung controller, a cable or switch port. With the owner's go-ahead it ran the read-only LAN sweep,
which found the second miner and no first one at any address, ruling out the changed address. The owner then checked
by hand: the router still listed the lease, a second computer could not reach it either, the port lights
blinked, replugging the cable changed nothing, and the box blew warm air at normal draw on a separate meter. The
agent's reading: the port lights come from the Ethernet chip and say nothing about the operating system; a stale
lease in the router is not a live client; a live system would have announced itself after the replug. So the
controller's operating system was hung while the board kept drawing full power, a state not seen before on this
unit (earlier hung controllers drew about 34 W).

The owner asked for a power cycle and a fifteen-minute watch. The agent ran the by-hand cycle command and it refused:
it takes the typed confirmation only from a real terminal and has no bypass. The agent did not fake a terminal or
drive the plug around the guard; it asked the owner to type the command, which he did. The plug was off for two
minutes, the miner gave its first hashing sample one minute after power returned, and the hold released after
two hashing samples as designed. Fifteen minutes on: every poll answered, seven hardware errors all inside the
first ninety seconds and none after, no restart, fans settling, the same clock and voltage as before.

At the owner's word the agent then read the miner's own log once (pool lines withheld, nothing saved). The log stops
in mid-routine at the second the service lost the miner: temperature lines every five seconds, shares accepted
ten seconds earlier, normal chip temperatures, no error line of any kind, and the next line is the evening's
boot. A network fault would have left a miner that kept logging and complained about its pool, so this was the
whole controller stopping at once. The agent said what it could not say: why. Nothing points at heat or at the
550 MHz and 0.44 V setting, and one event cannot clear the setting either. The soak had been clean for 29 hours
before the freeze and its count starts again from the boot.

Left open, for the owner to decide: a time limit on the "working watts" hold (the agent proposed one cycle after some
hours of silence while the plug answers and the computer's LAN is up, in the manner of the existing pool-down
rule, with a louder record than one event line; the cost is one wasted cycle if a miner has only changed
address). No code was changed in this session. The stale-share design review is still waiting.

Addendum, 2026-10-06 late evening, same session. The owner called the nineteen hours "a failure of planning and
anticipation" and set the rule himself: no more than 30 minutes unresponsive while the computer can reach the
plug, one hour as the ceiling, an escalation ladder in time with no big gaps, and a diagram. His reasoning for
trusting the plug: the plug, the miners, the router, the computer and the switches between them share one UPS.
He asked for the design from a separate session on the strongest model, in plan mode. The agent wrote the brief
and put four objections into it for the design session to test, not to accept: a reachable plug does not fully
prove the miner's wire; a flat 30-minute rule would cycle a healthy miner all through an internet outage; a
daily cap and "ironclad" contradict each other on a bad day; and software on one computer cannot watch that
computer, nor did anyone get told for nineteen hours. The session was fenced off from the repository, the miner,
the plug and the service.

It returned a design, a diagram and an evidence file, kept outside the repository. Its findings, not yet
reviewed by anyone: today only a silent miner drawing little power is ever cycled; silent at full power,
answering but not mining, a plug that misses a poll, and a reached cap all mean never or up to a day; a single
missed plug reading resets the whole ladder; a login error counts as unreachable; the polling thread can die
while the health check says all is well. Its recommendation is one clock that only a hashing sample, a hold by
hand or a cycle can reset, with the meter allowed to delay a cycle to minute 30 and no further. Eleven decisions
are the owner's. The dispatching session checked that the files exist and hold no address or secret, and left the
judging to the owner and a fresh reviewer. Nothing is built.

Two smaller things from the same evening. Forty-two minutes after the boot the miner's mining process restarted
by itself, with single lost polls to both miner and plug around it. The agent reported it as unexplained and as
counting against the clock setting until explained. The owner explained it: he had been moving the two network
switches onto the UPS. One read of the miner's log agreed: an orderly shutdown with the process's own exit
summary, no error before it, at the second the link dropped. The 22 unnamed rows the service logged were that
summary, and naming them went into the deferred list in `docs/plan.md` at medium priority. The owner also asked
that a power cycle run by hand show on the charts. It is already recorded in the event log, but the page draws
it with the button glyph instead of the plug-cycle letter; the agent proposed fixing that with the ladder work.

## 2026-10-08 evening, session AX (ab8496bc): the controller restarts itself, and the soak at 550 ends short

The owner's prompt was two words, "load gbox". The agent read the status file, then the live logs, and found two
events from the same evening that no one had seen yet. It reported them before anything else.

Background the log did not yet hold: on 10-07, just after midnight, the accepted-share counter stopped for five
minutes while the hashrate, the watts and the temperatures stayed normal. The watchdog's share-stall rule sent
the first restart it has ever sent, and the miner came back. An earlier session recorded that in the status file
only (its session ID was not written down). The soak count at 550 MHz and 0.44 V started again from there.

What the agent found on 10-08. At 20:53 the service lost the miner. The plug kept answering and read 12 to 16
watts for three and a half minutes, then the miner came back by itself. The service had not cut the power, and
the watchdog's one soft restart in that window timed out. The boot that followed was a bad one: the board
initialised, took two shares, then failed its chip checks, and for fifteen minutes one chip of sixteen produced
work at full watts. A few shares still trickled in, so the five-minute share-stall rule did not fire until 21:12.
Its restart cured it. The soak had run 44 hours 46 minutes without a single bad row before this: past the
33-hour mark the old setting never beat, short of the 72 hours that count.

The agent asked whether the owner had touched anything, and recommended reading the miner's own log at once, since it
truncates itself within hours. The owner's answer: nothing touched at that time; earlier he had read data from
another test by the other developer, at least twenty minutes before. At his word the agent read the log once
(pool lines withheld, nothing saved). It showed normal work and accepted shares up to the second of the stop, no
error line, and none of the shutdown lines an orderly exit leaves. The agent's reading, given with its evidence
and marked unverified as to cause: the mining process died and the controller restarted itself. Three facts
support it. The first failed poll was a refused connection, which means the controller's network was still up
with the mining port closed; a power loss gives a timeout. The plug read 12 to 16 watts, where the earlier
power-supply dropout read about 4. The miner's own reboot counter read 3 afterwards. On the owner's earlier read, the
agent said nothing ties it to the event (no settings line, no event line, five minutes of normal work before the
stop) and said how far back it had and had not looked. The agent's output limit cut off the last part of the
window; it did not send a second request and said so.

Separately, that morning the board had run hot for 51 minutes (74 C at the peak, fans up), starting 37 minutes
after the heat guard's timer ran out. The guard would have stepped the clock down.

The agent recommended going back to 525 MHz, the setting with a clean 88 hours behind it: three silent events
in three days at 550 (a freeze at full power, a share stall, a self-restart), none with an error line, none
direct evidence against the setting, but a pattern. The owner decided otherwise: keep 550, and restart the heat guard
for 80 hours. The agent did that and verified the guard was running. A fresh count runs from 21:13.

The owner also said he would run a fan-control setting and read tests from the other developer the next morning. The
agent raised two conflicts: the heat guard would write a clock change in the middle of the test if the board
warmed, and the service polls the miner every 30 seconds while the firmware wants one request at a time. The owner
settled the first: the guard is stopped in the morning, at his word. The second is open.

For the watchdog ladder design, still undecided: a trickle of shares can hold off the share-stall rule for
fifteen minutes on a board that is nearly dead. No code was changed in this session.

Addendum, 2026-10-08 late evening and 2026-10-09, same session.

The owner noticed that the plug watts had jumped since the restart: "It seems back in the higher watts mode at any
given clock rate." The log agreed: about 175 W flat against 166 W in the soak that had just ended, at the same
clock, voltage, fan speed and hashrate. Cause unknown, and the data could not say which of the evening's two
restarts selected the state. The board ran a little warmer in it, which left less room under the heat guard.

The owner then changed the guard: "increase the heat guard by a couple of degrees. I'd rather keep running as-is and
see the long term trend. The only thing I'm really worried about is peak chip temp sustaining above 85 for more
than 5 min." The agent turned that into two rules. The hottest chip's five-minute level must read 85 C or more
on two reads in a row before the guard acts (one read had been enough). For the board sensor the agent did not
take "a couple of degrees" literally: that morning the board had held 72 C or more on three rows in a row while
the hottest-chip level stayed at 83 to 84, so a 72 C rule would have stepped the clock down on exactly the kind
of morning the owner wanted to ride through. It set 75 C, said so plainly as its own choice with the numbers, and
recorded it as unconfirmed until the owner answered. He confirmed 75. The guard is a small script outside the
repository; the new rule was tried on made-up rows and on the live log before the relaunch.

The night was not clean. The controller hung twice, a little before midnight and again about an hour and a half
later. Each time the watchdog tried two soft restarts, both timed out, and it cycled the plug about ten and a
half minutes after the miner went silent. Both boots came up properly, and the standing power-cycle check found
nothing wrong in the twenty minutes after either. At the owner's word the agent read the miner's log once for both
hangs. Each shows only routine lines up to the stop, shares accepted seconds earlier, normal chip temperatures,
then nothing until the next start: the whole controller stopping at once, as on 10-06, with one difference. This
time the hash board dropped its load within seconds, where on 10-06 it kept drawing full power for nineteen
hours. Heat is ruled out as the trigger for these two. That is four controller-level stops in four days at this
setting, none with an error line. The agent repeated its recommendation of 525 MHz and noted that the last three
events all followed the move into the higher-watts state, as a correlation and nothing more. The owner kept 550.

In the morning the owner ran the other developer's test. The agent stopped the heat guard first, at his word, so that
it could not write a clock change into the middle of the test, and relaunched it afterwards for the time left.
What the service's own log shows of the test: four settings writes (two at 525 MHz, one at 575, then back to
550), no restart, the temperature target unchanged. After every write the fans ran high for eleven minutes, the
spike any settings write causes, and then settled at the same speed as before, at every clock. So no lasting
effect on the fans was visible. The agent said what it could not see: a separate fan-control value would not
appear in the columns the service logs. The higher-watts state held at every clock, about ten watts above the
earlier readings at 525 and at 550, and a voltage step again changed nothing in the watts. The 550 count was
restarted from the last write, since the miner had spent two hours at other clocks without restarting.

Left open: the cause of the freezes and of the two power states; whether the service should pause while another
tool talks to the miner; the watchdog ladder decisions and the stale-share review, both still waiting. No code
was changed.

Second addendum, 2026-10-09 afternoon, same session. The owner answered the open points in one line: count the soak
from the last settings write, read the miner's settings lines, run the heat guard past its old end, and leave
the ladder and stale-share decisions for later. The one read of the settings lines settled the fan question
from the miner's side: all four test writes carried only a voltage and a clock, and the remaining fields and the
fan target on the line read the same value on every write and on the four process starts before the test. No
fan value changed. What those fields mean is not established. The agent relaunched the guard to end eight hours
past the 72-hour mark, an end time it chose and said so.

The owner asked for the results as a Markdown file and an HTML page he could share with the other developer. The
agent wrote them as a neutral test report (how the readings were taken, the four writes, the fan spikes, the
settled readings per step, the unit's state during the test, and what is not established), kept them outside
the public repository, scanned them for addresses, names and secrets, and told the owner the page had not been
viewed by the agent. The owner opened both and approved them. Sending them is his.

Third addendum, 2026-10-09 early afternoon, same session. The owner ended the soak by hand: he wanted the metering
plug on the second miner, so that its watts would be visible for another clock and voltage test the other
developer had asked for. His instruction was to shut down the service and the heat guard and then cut the power
gracefully. The agent stopped the service with the sanctioned stop script (a dry run first) and the guard by the
pid it had launched. It could not switch the plug off: that command asks for a typed word and refuses without a
terminal, there is no bypass, and the agent did not look for one. It told the owner the command to type. It also said
what "graceful" amounts to here: nothing in the toolkit stops the mining process before the power goes, so the
only real preparation is that the service is already down and will not react to the cut.

The agent raised one trap unasked. The configuration still names that plug as the first miner's, and the
watchdog is armed. With the plug on the second miner and the first one off or elsewhere, a running service would
log the wrong miner's watts and could cut power to the wrong miner; and the service starts by itself at the next
sign-in. The service stays stopped until the plug is back or the configuration is changed at the owner's word.

The owner moved the plug and put the first miner back on wall power "to keep it warm", and thought it had ridden
through the swap on its power supply's hold-up time. The agent read both miners once each. Both showed a mining
process only a few minutes old, so by that measure neither rode through; the agent added that the reading
cannot tell a full power loss from a controller that stayed up while the mining process restarted. The first
miner now runs with nothing watching it, at a setting that froze its controller four times in four days. The
agent said so and offered to run the service with the plug taken out of the configuration. The owner chose to leave
it as it is.

Fourth addendum, 2026-10-09 afternoon and evening, same session.

With the plug on the second miner, the owner asked for its watts by hand a few times and then for a log: a reading
every two minutes for three and a quarter hours. The agent wrote a small logger outside the repository that asks
the plug only, never a miner, and switches nothing, and left it running detached. The owner asked for readings as the
test went on, and the agent reported each step in the watts as it appeared. When he asked what the miner's
settings were, the agent read that miner once, and at his word read its settings lines once more: four lines,
each matching a step in the plug log to the minute. It kept count of the requests it sent to a miner that
someone else was testing, and said the count.

What the log showed on the second miner: each 25 MHz clock step moved the wall draw by 4 to 4.6 watts; the step
from 0.44 to 0.43 volts at the same clock moved it by nothing measurable, the same result as on the first miner
that morning; and after every write the draw sat two to three watts under its final level for about a quarter
of an hour. The agent guessed the dip was the fans and labelled it a guess, since nothing had logged fan speeds.
The fan fields in the settings lines never changed on this unit either. At the owner's word the agent closed the log
and packaged it for the other developer: the readings, and a summary as a Markdown file and an HTML page, kept
out of the public repository and scanned for addresses, names and secrets.

The owner then put things back: the second miner on plain mains, the plug on the first miner, which booted. The agent
checked the plug's watts and the first miner's status against that account before starting anything, started
the service from its start-up script, confirmed the health check and advancing samples, and relaunched the heat
guard. With the plug back where the configuration says it is, the trap raised earlier was closed.

The owner had looked at the hours the first miner ran unwatched and thought it might not have been hashing. The agent
read the miner's own log for that stretch. It had mined without a break for three and a half hours at the usual
share rate and normal temperatures, with no error line. The hole was in the service's record: the service was
stopped, so it drew no rows, and its uptime section shows that stretch as a restart with the cause "unseen". The
agent said it did not know which page the owner had been looking at, and that the pool's share history would confirm
the reading.

Last, at the owner's word, the agent checked which power state the boot had landed in once the fans had settled:
the higher one again, 176.7 watts at 550 MHz and 0.44 volts with the fans at their usual speed, against 165.8 in
the last long clean run. All three cold boots measured since the state appeared have come up in it (a fourth, the
afternoon's start on wall power, had no meter on it). Cause still unknown.

### Addendum 5, 2026-10-10 08:15, session AX (ab8496bc): the second miner back on its preset, and a night of seven controller stops

In the evening the owner asked for the clock and voltage on the second miner, now back on plain mains. One status read
and one settings read showed it on its stock preset, 850 MHz with 0.44 volts listed for that preset, and no longer
on the manual 875 MHz plan the test had ended on. Its mining process had started when the plug was moved back, so
the change came with that restart; whether the restart dropped the manual plan or someone chose the preset is not
known. The start-up settings line had already rolled off the miner's log, so the voltage is the preset table's
figure and not a logged one. The agent said so.

In the morning the owner asked only to save and push. The state check that precedes every save found the first miner
down, so the agent read the night before writing anything.

- The controller stopped answering seven times between 20:43 and 06:49. The first time it came back by itself
  within a minute; the other six needed the watchdog. Each time the wall draw fell from about 177
  watts to 33 to 47, the same signature as the two stops the night before. Board 61 to 66 C and hottest-chip level
  73 to 75 C before each stop, so not heat.
- After the first three stops the owner lowered the clock from the dashboard to 525 MHz at 21:32. The miner then ran
  5 h 37 min clean, stopped again at 02:59, ran 2 h 52 min from 03:42, and stopped at 06:34. The lower clock did
  not end the stops.
- The watchdog power-cycled it eight times. Five cycles brought it back hashing within a minute or two. Four of the
  runs that followed lasted under ten minutes before the next stop. The cycle at 03:10 brought nothing back and
  the next one, at 03:23, did.
- The last two cycles, at 07:00 and 07:13, brought nothing back: the controller drew 33 watts and never answered.
  The boot check read that correctly as "powered, not hashing" and handed over to soft restarts, which all timed
  out.
- At 07:25 the watchdog reached its cap of eight power cycles in 24 hours, and at 07:42 its cap of twenty restarts.
  It is now doing nothing by design. The first cycle leaves the window at 21:02 tonight.
- The heat guard never acted. It acts only at 550 MHz and the clock has been 525 since 21:32.

Finding: a power cycle no longer reliably recovers this unit. Three of the night's eight did not, and before
this night every stop had ended at the first cycle. The agent did not cycle the plug itself (that command needs the owner's own terminal) and changed no setting. It
reported the miner down and left the next step to the owner: a hand power cycle with a longer off time, or leaving it
off and looking at the controller and its supply.

Nothing in the code changed. The caps worked as designed, and they are also why the miner will sit idle for
thirteen hours unless someone steps in; that belongs with the watchdog ladder decisions still waiting.

### Addendum 6, 2026-10-10 08:17, session AX (ab8496bc): back after a hand power-off, and a dashboard bug

The owner cut the first miner's power by hand for about two minutes and asked for a quick check before leaving. It
answered about a minute after power returned and hashed normally at 525 MHz: seven samples, all good, no hardware
errors, shares accepted. The agent noted two limits on that reading. The fans were still at boot speed, so which
power state the boot landed in could not be read yet. And the watchdog's two daily caps stay full until about
21:00, so a controller stop before then gets no automatic restart or power cycle.

The owner also reported a bug from the morning: while the dashboard waits for a miner login that cannot succeed,
because the controller is hung, none of its controls respond, including Hold. Hold acts on the service and not on
the miner, so it is wanted most at exactly that moment. The agent logged it in the plan's deferred table as
reported, not reproduced, with a first step (reproduce against the fake miner with logins timing out) and a
proposal to fix it with the watchdog ladder release.

### Addendum 7, 2026-10-10 11:55, session AX (ab8496bc): the power state flips at a hashboard reset, then the miner goes dark

The owner asked for the power state of the morning's boot and, watching the dashboard himself, saw it in the low
state. The agent's read agreed at first and then found more.

- For its first 14 minutes the boot drew about 154.8 watts at 525 MHz, which is the low state (157.5 with settled
  fans in the clean days at this clock, against 169 to 170 in the high state).
- Then the hashboard faulted: failed chip addressing, failed temperature-sensor reads and one failed init in the
  miner's log labels, five board resets in two minutes, the wall draw down to 19 watts. The mining process did
  not restart and every poll answered, so the watchdog had nothing to see.
- The board came back in the high state, 169.9 watts with the fans at their usual speed.

Finding: the two power states can change places inside one boot, at a hashboard re-initialisation. The agent
offered the inference that the state is set when the hashboard initialises and not at power-on, and labelled it
as one observation. Until now the state had only been compared across cold boots.

Nine minutes later the miner stopped answering. Three hours on, the owner asked whether it answered on any port and
what had happened. It did not: no ping, no address-table entry, and ten ports each timing out, none refused. This
stop differs from the others. The wall draw fell over ninety minutes to a flat 12 watts, where earlier stops sat
at 33 to 47. The watchdog, still at its daily caps, logged once that it would not restart and did nothing more.

The agent's reading: eight stops since the evening before, at both clocks, none of them hot, with the runs
between them shrinking from hours to minutes, and now a hashboard fault as well. That points at hardware
(controller, hashboard or the supply feeding them) and not at a setting, and the agent could not tell which from
the outside. It told the owner another power cycle would be a test and not a fix, and suggested a longer off time or a
different power supply as the cheaper experiments. It did nothing to the miner or the plug.

### Addendum 8, 2026-10-10 12:35, session AX (ab8496bc): the two miners swap power supplies

With the first miner dark, the owner laid out two ways to put it on his stronger supply (12.2 volts against the
brick's 11.8): share that supply with the second miner, or swap the two supplies and move the metering plug with
the first miner. He asked the agent to think it over and check the records, recalling that the higher voltage had
made this miner draw more and run hotter, and that the board resets more often in its higher power state.

What the records held, and what the agent made of them:

- The first miner had already spent time on that same supply in September, at 575 MHz. Within ten minutes it had
  its first board resets in days and its draw stepped up, and one night on it had seven controller hangs, six of
  them within half an hour of a boot. The owner had swapped back. The entry of the time concluded that the board's
  power-up was what was marginal, not one supply.
- On the power state and the stops: mostly as the owner remembered, with two exceptions the agent named. The stop that
  ended the long clean run happened in the low state, and the high state had also run twelve hours clean.
- No record was found of 525 MHz on the strong supply; the agent said its search was not exhaustive.

Recommendation, accepted: the swap, as a diagnostic and not a fix. It separates the two suspects in one move (if
the second miner starts hanging on the brick, the brick; if the first keeps hanging on the strong supply, the
miner itself). Sharing one supply was advised against: it removes the only recovery tool and ties a healthy miner
to a faulting one. The agent asked first for the cheaper check, a meter on the brick.

The owner's readings: the brick gave 11.89 volts nearly unloaded and 11.84 with the second miner hashing on it; the
strong supply 12.18 at its terminals and 12.11 at the first miner. The agent's reading: the brick regulates
normally, so a sagging supply is not what stopped the first miner, with the caveat that a meter cannot see brief
dropouts and a clean day for the second miner on the brick is the remaining test.

After the swap both miners hashed. At the owner's word the agent set the first miner's voltage setting from 0.44 back
to 0.41 at 525 MHz; the wall draw did not move, as on every earlier voltage change. Eleven minutes into the boot
the hashboard faulted again, as it had that morning on the brick at fourteen minutes: the draw fell to 53 watts,
the board reset eighteen times, and it came back drawing about 181 watts with the fans not yet settled. The mining
process did not restart. So the fault that follows a boot by ten to fifteen minutes has now been seen on both
supplies in one day, and in September's record as well.

Left open: the heat guard still acts only at 550 MHz and so does nothing at 525; the watchdog's daily caps stay
full until the evening; the second miner runs unwatched on the brick.

### Addendum 9, 2026-10-10 12:52, session AX (ab8496bc): a quarter hashrate after the fault, cured by a soft restart

The state check that followed the last push found that the first miner had not recovered from its hashboard fault
on the strong supply. It drew a full 181 watts but hashed at 150 to 260 GH/s against a normal 690 or so, with
shares down to about one a minute. The mining process had not restarted, every poll answered, and shares still
trickled in, so nothing in the watchdog's rules would have fired even without its caps. The miner's log labels
for the fault were far heavier than the morning's: 61 chip self-test errors, 33 failed sensor reads, 15 failed
inits.

The agent reported it as the same picture as the broken boot two days earlier, which a restart had ended, and
asked before sending one. At the owner's word it sent a soft restart. The miner was away for 28 seconds and came back at
full hashrate with its settings kept.

Seventeen minutes on, at the last read: clean, no hardware errors, no board resets, 48 shares accepted, and a
settled draw of about 183 watts with the fans at their usual speed. That is the highest steady figure recorded at
525 MHz: 157.5 in the low state on the brick, 169 to 170 in the high state on the brick, 183 here. The earlier
boot on this supply, before its fault, had been heading for a lower figure (165 watts with the fans still falling),
so the two power states appear on the strong supply as well, some thirteen watts higher each.

Small gap noted for later: the event log recorded the agent's restart as the miner restarting "on its own",
because a restart sent from the command line is not attributed.

### Addendum 10, 2026-10-10 13:00, session AX (ab8496bc): first reads of both miners on their swapped supplies

The owner asked how the second miner was doing on the brick. One status read, 35 minutes after the swap: one unbroken
mining process, its usual hashrate at the preset clock, no rejects, no board resets, three hardware errors. Chip
and board ran about three degrees warmer than the evening before on the strong supply, with the board sitting at
its fan target. It has no meter on it now, so no watts.

The first miner, on the strong supply, was 25 minutes past its soft restart at the same point: no hardware
errors, no board resets, hottest-chip level 73 C, a steady 183 to 184 watts.

Neither reading settles anything yet. The test the swap was made for is a day: the second miner clean on the
brick clears the brick, and the first miner's behaviour on the strong supply says whether the fault is its own.

### Addendum 11, 2026-10-10 13:45, session AX (ab8496bc): the watchdog re-armed by raising its daily caps

Both miners had run clean for over an hour on their swapped supplies when the owner asked for the watchdog to be
restarted "or otherwise re-armed" so that it could act if needed, deployed.

A restart alone would not have done it, and the agent checked before trying: since an incident in September the
service rebuilds both rolling counts from its own event log at every start, exactly so that a restart cannot hand
the watchdog a fresh day. The counts stood at 20 restarts and 8 power cycles against caps of 20 and 8.

Alternatives considered: editing the night's lines out of the event log (declined, it is the record), or raising
the caps in the configuration. The agent raised them, restarts 20 to 30 and power cycles 8 to 10, the latter being
the most the configuration accepts. It backed the file up first, validated it, stopped the service with the
sanctioned script and started it from its usual launcher. Verified afterwards: the service picked up 20 and 8 from
the log, so it now has ten restarts and two power cycles in hand, the plug still armed and the miner still hashing
through the restart of the service.

Told to the owner: this is a larger allowance, not a reset. The night's entries start leaving the window in the
evening, after which the higher caps simply stay higher until someone puts them back. Whether 30 and 10 should be
the standing values is his call, and it belongs with the watchdog ladder decisions.

### Addendum 12, 2026-10-10, session AX (ab8496bc): the higher caps become the standing ones

Asked whether the raised watchdog caps should stay or be put back once the night's entries left the 24-hour
window, the owner decided: "caps stay at the higher levels." Thirty soft restarts and ten power cycles in any rolling
day are now the standing values on his machine. Nothing further was changed; the configuration already held them.
The shipped defaults are untouched.

## 2026-10-10, session AY (fbfe116e): an evening read of both miners on the swapped supplies

**Goal, in the owner's words:** "check how both boxes are doing." Then: "Save everything for the night."

A read-only session. Nothing was sent to either miner, the plug or the service, and no code changed.

**What was read.** About nine hours after the power supply swap, both miners were hashing. The SC-BOX on the
larger supply had run 9 h 15 min since its midday soft restart without a process restart: every row at 525 MHz
and 0.41 V, no hardware errors, 1,220 shares accepted and none rejected, board at most 67 C, the wall draw steady
near 184 W (the higher of its two watts states). Its own log showed one hashboard re-initialisation in the
afternoon that recovered by itself and cost nothing. The HS-BOX on the 360 W brick showed under three hours of
uptime, which the agent flagged as the one thing that needed explaining.

**The agent's reading, and the owner's correction.** The service log had lost sight of the SC-BOX's plug for about
three minutes in the early evening, and the HS-BOX's restart fell in the same minutes. The agent offered a power
event as the likely cause and labelled it an inference. The owner supplied the fact: he had been changing power
connections on both miners in those minutes. So the restart was his work, not the miner's and not the brick's.
The SC-BOX kept its uptime through it.

**Decision (the owner).** The agent asked whether the HS-BOX's clean day on the brick should start again from the
restart. The owner: "the earlier stretch counts." The brick's test therefore runs from the swap at midday, with the
evening restart set aside as owner-caused.

**Standing check.** No watchdog power cycle since the morning's, so there was no new aftermath to read. The
rolling counts had begun to age out as expected: 16 restarts and 6 cycles against the standing caps of 30 and 10.

**Left open, unchanged:** the heat guard watches only 550 MHz and so does nothing at 525; the HS-BOX has no
watchdog; the watchdog ladder decisions, the stale-share review and the dashboard login-wait defect still wait.

### Addendum 13, 2026-10-11 14:30, session AX (ab8496bc): a day on the swapped supplies

The owner asked the next afternoon how things stood. The agent read both miners and the night.

- The second miner had run on the brick for a day: its usual hashrate, two rejects in over two thousand shares,
  no board resets. It had one process restart the evening before, in the same three minutes in which the metering
  plug was unreachable from the PC. The agent offered a network interruption as the likely cause and said it had
  not confirmed it.
- The first miner ran 13 hours 24 minutes clean on the strong supply, in its higher power state, and then stopped
  six times in twelve hours. The watchdog, with its raised caps, power-cycled it five times and soft-restarted it
  once, and each of those worked.
- Two of the six stops were of a different kind: the controller stopped answering while the wall draw stayed at
  full power. The watchdog reads that as a working miner it cannot reach, and by design sends nothing and counts
  nothing until it can. One lasted 27 minutes. The other lasted 477 minutes, and ended only when the draw fell
  and the ordinary ladder took over. Whether the board was hashing through those hours is not known from here.
- The boot fault repeated: a start in the lower state, a hashboard fault about eight minutes in with 74 board
  resets, and a return in the higher state.

The agent's conclusions, as given to the owner. The swap answered its question: the brick ran a healthy miner for a
day, and the first miner showed both of its faults on both supplies, so the fault is the miner's own. And the
eight-hour outage was not a cap problem but the gap already written up after the freeze five days earlier: a
frozen controller at full power has no time limit. The owner's rule for that (at most thirty minutes unresponsive
while the plug is reachable) is in the ladder design, which still waits on his decisions. The agent named
building that limit as the cheapest improvement available and changed nothing.

### Addendum 14, 2026-10-11 23:30, session AX (ab8496bc): the cap ceiling raised, and a count of fault types

The owner, in the evening: "check the 2 boxes. GBOX website is hung and not accepting the password to log in to the
box." Later: "fix it so there are power cycles left in the next few hours. I am getting despondent about this
SC BOX. It lost the ability to run stably! I put it down to 500 MHz just in case it would help. Not so far."
And last: "I have seen a controller board for the BOX series for sale for $157. I might just buy it because
this is a nightmare. Please count the number and percentage of controller-caused issues vs. hashboard issues,
for the whole data set."

What the evening showed.

- After the afternoon read the first miner hung five more times, each ended by a watchdog power cycle. The owner set
  500 MHz from the dashboard at 18:16; two more hangs followed at that clock.
- The tenth cycle in 24 hours was spent at 21:02. At 22:44 the box hung again and the watchdog logged that it
  would cycle but was at its cap. The dashboard was stuck on a login the hung box could not answer, which is
  the bug the owner logged the day before.
- The agent told the owner to run the cycle with the prompt prefix of the agent harness. That was wrong: the command
  takes its typed confirmation only from a real terminal, and refused. The owner ran it in his own terminal. The
  agent declined to call the plug code directly to skip the confirmation without his explicit word.
- The boot after that cycle faulted two and a half minutes in (29 board resets, one sample at 46 W) and came
  back at the same wall power as before, not a higher state.

Decision, the owner, after the agent set out three options: raise the ceiling. The cap was already at the highest
value the config accepted, so more cycles meant changing the validation limit in code, and the harness
permission check refused the first attempt as weakening a safety limit. The agent stopped and asked. With
The owner's go-ahead the ceiling for power cycles per day went from 10 to 20 (one line and its test), the live
config to 20 cycles and 40 restarts, and the service was restarted. The agent's stated view: ten cycles in a
day already says cycling is not curing the box, so this buys uptime overnight and not stability.

The fault count, over every stored log (2026-09-05 to 2026-10-11, about 102,700 samples, de-duplicated across
five log files). Method: a controller-type episode is a run of two minutes or more in which the box does not
answer; a hashboard-type episode is a burst of board resets, a collapse of hashrate, or a stalled-shares
restart while the box does answer. Deliberate power-offs (6) are left out.

| | Controller-type | Hashboard-type |
|---|---|---|
| Whole record | 61 (41.8 %) | 85 (58.2 %) |
| September | 39 | 70 |
| October | 22 | 15 |
| Last 3 days | 20 | 11 |

- Of the 61 controller-type episodes, 45 had the plug reading a hung box with the board off, 12 were frozen at
  full power, and 4 predate the meter. 44 were ended by a power cycle.
- The two types travel together: 32 of the 85 hashboard episodes came within twenty minutes of the box
  returning from a controller episode, and 12 of the 61 controller episodes came within thirty minutes after a
  hashboard episode.
- The hashboard count is inflated by size and by September: the median reset burst is two resets, which the
  box rides through, and September includes the clock trials that pushed the board on purpose.
- These are symptoms, not causes. A box that stops answering is counted as controller-type whether the
  controller failed by itself or was brought down by the board or its power.

Left open: the full test suite was started and had not reported when this was written (the config and
watchdog test modules pass); the dashboard login-wait bug; the full-power-freeze time limit.

### Addendum 15, 2026-10-12 10:20, session AX (ab8496bc): the night after the ceiling change

The owner, in the morning: "read both miners", then "save everything and push". Read-only; nothing was changed.

- The first miner ran 4 h 44 min after the hand cycle, then hung at about 03:48 with the plug reading a hung
  box. Two soft restarts timed out, the watchdog cycled power at 03:58, and the box answered a minute later:
  eleven minutes down.
- The boot fault came again, five minutes in: 134 board resets across four minutes, the draw falling to a few
  tens of watts for about two minutes, and the miner's own log showing 62 chip self-test errors and two
  temperature-sensor failures. It returned at the same wall power as before, and then ran unbroken for more
  than six hours to the morning read at 500 MHz.
- The raised ceiling was not what saved the night. Earlier cycles had aged out of the 24-hour window by 03:58,
  so that cycle was the ninth in its window and the old cap of ten would also have allowed it. The agent said
  so to the owner.
- The second miner, on the brick, passed 39 hours on one mining process with no board resets.

Still open, unchanged: whether the 20 / 40 caps stand, the full-power-freeze time limit, the dashboard
login-wait bug, and the controller-board question.

### Addendum 16, 2026-10-12 19:00, session AX (ab8496bc): the caps stand, and a quiet day

The owner, mid-morning: "caps stay at 20 / 40". The agent had proposed the raised caps for one night only and had
asked; the decision is his, and the values (20 power cycles and 40 restarts in 24 hours) are now the standing
ones. Nothing on the machine needed changing.

Evening read, at his word ("read both miners"), read-only. The first miner had hashed just under fifteen
hours without a stop at 500 MHz since the 04:00 boot: one missed read in more than a thousand samples, no
board resets after the boot fault, and the same wall power throughout. The watchdog had sent nothing since the
03:58 cycle. The second miner, on the brick, passed 48 hours on one mining process with no board resets.

One long stretch does not settle anything: the first miner ran thirteen hours clean two days earlier and then
stopped six times in twelve hours. Open and unchanged: the controller-board question, the full-power-freeze
time limit, the dashboard login-wait bug.

## 2026-10-14, session AZ (ba309f20): the slide decks, and a diagram of the setup

The project has been presented, and none of that work was logged. This entry records it. The first two parts
are reconstructed from the two sessions' transcripts and the files' timestamps, not written at the time.

**The demo deck (session 026605ce, built around 2026-09-30, reconstructed).** the owner gave the agent his notes
for a demo to his Outskill AI class: "make it pretty enough to show hundreds of people." The agent built 24
slides with pptxgenjs from a single script: dark background, amber accent, a `> kicker` label above each title.
They tell the story of the failing miner and then how it was built with Claude Code. The owner then edited the deck
by hand in PowerPoint, adding photos and more slides; it now has 36 slides.

**The prompts slides (session 756fe544, 2026-10-07, reconstructed).** the owner: "recreate the first 10 or so
prompts I gave you... I'm giving a presentation on the project," for an audience that may never think of
hardware debugging. The agent rebuilt them from the 2026-09-05 transcript as three slides in the same style,
one prompt and its finding per slide: "investigate, plan, touch nothing", the root cause eight minutes after
the go-ahead, and one approved experiment on a token budget. The owner: "I will add the slides into those with
PowerPoint. Don't try to insert them." He merged them into the demo deck as slides 6 to 8.

**The setup diagram (this session).** the owner asked for one more slide: a diagram of the essential parts, the PC
running gbox, the SC-BOX, the LAN and the Wi-Fi Kasa HS110 plug. Before drawing, the agent asked him to
confirm three facts rather than take them from old notes: the PC and miner are wired to the LAN, the plug is
on Wi-Fi on the same LAN and gbox reaches it locally, not through TP-Link's cloud, and the plug switches the
miner's power supply. He confirmed all three and said to leave the UPS out. Because he had edited the deck
since, he asked for a stand-alone slide to paste in rather than a change to the deck.

The slide, "Four parts, one home LAN", shows the three devices, the LAN as a full-width box, Ethernet and Wi-Fi
links, and the power path from the wall through the plug to the miner, all as native PowerPoint shapes he can
edit. The first render, exported through PowerPoint, had a fifth box, the wall outlet, whose label overran
and which contradicted "four parts"; the agent replaced it with a labelled arrow. The skill's file validator
did not run on this PC (a Python package it needs is missing), so PowerPoint opening and rendering the file is
the only check it had.

Where the decks live: the repo is public, so the agent offered a gitignored `talks/` folder in the project or
a commit to the repo. The owner chose the gitignored folder, so he can keep editing and nothing reaches GitHub
unasked. He means to publish the deck to the Outskill class alumni; before that, a scan of the slide text,
notes and metadata found no addresses or secrets, but did find two other people named, an editor name in the
file metadata and edit history, and eight screenshots and photos only he can check. The slide style is also
kept as a reusable template for future decks.

## 2026-10-16, sessions AZ (efdf17a8, 2026-10-13) and BA (787f1a7a): the grid outage, three days off by choice, and a boot by hand

Two sessions in one entry. The first is reconstructed from the status checkpoint it left, not written at
the time; the second is this one. A note on letters: two sessions were both labelled AZ, the outage session
on 2026-10-13 and the slide-deck session on 2026-10-14 already in this log. The IDs tell them apart, which
is what the IDs are for. This session is BA.

**The outage (2026-10-13, reconstructed).** the owner, at 14:00 on a Tuesday: "pick up gbox, hold the service. I
need to shut off the SC BOX and HS BOX. Grid power outage", then "both boxes are off, update STATUS.md and
stop." Both miners had dropped off the LAN six minutes earlier. The agent placed an open-ended hold, but a
power cycle was already in flight: the relay had opened at 14:02 and the cycle finished anyway at 14:04,
turning the plug back on, because a cycle is one blocking off-wait-on sequence that a hold cannot interrupt
once the relay has opened. Six direct attempts to switch the plug off all timed out; the plug itself had
gone unreachable with the rest of that network segment. The owner switched the box off by hand. Design finding
for the ladder list: **a hold should abort an in-flight cycle's "on" half**, or the hold command should at
least warn that a cycle is in flight. The owner also swapped the supplies back the same afternoon: the first miner
on the 360 W brick through the smart plug again, on the house UPS; the second miner on the strong supply on a
regular circuit. The service stayed up and held through the outage; the PC was on the house battery.

**Three days off, on purpose.** the owner, tonight: he "intentionally had the SC BOX off for a couple of days while
working on a new node, and didn't think the power draw was worthwhile." So the 81 hours of timeouts in the
log from 10-13 13:53 to tonight are not a fault and not a watchdog gap; the hold did exactly what it was for.
The plug came back on the network 10-15 and went unreachable again for about twenty hours to 10-16 19:46;
cause not verified, and most likely his own power work. The second miner was back up before this session
started, unwatched as before.

**The boot (this session).** the owner: "cycled the SC BOX, read the boot", then "cycled by hand, with the button
on the HS110." The plug had read a steady 12 W for three days, which is the brick with a switched-off miner
behind it, not a hung one. At 22:52:33 the box answered HTTP already hashing: 500 MHz, hashrate at rated,
board 37 C, 149 W on the brick, no board resets. The hold released itself thirty seconds later on the second
hashing sample, as designed. The boot fault of 10-12 (a burst of board resets a few minutes in) did not
recur in the first few minutes; the hour watch the owner asked for continues after this entry, at his word:
"release the hold. Watch the box for an hour (low token use). at 500 MHz it can't get into too much trouble."

A small finding from the boot: a button press on the plug leaves no trace the service can see, so the
restart line attributed the boot to the 10-13 cycle ("restarted after [power: cycled #1 in 24 h ...]") and
reported 80 h 58 min unreachable. The counters are right (zero cycles in the window); only the attribution
is stale. Worth a line in the restart message when the last known cycle is days old.

**What was not done.** No code changed. The 10-13 design finding and the attribution note join the open
ladder list with the full-power-freeze time limit, the dashboard login-wait bug and the controller-board
question. The 149 W draw on the brick is the new baseline for this supply; the 157 W figure belonged to the
strong supply and should not be compared against it.

## 2026-10-17, from the linux-node-seed project (session 14ebca09): the miners move to a local DATUM gateway

Not a gbox session; recorded here because it changes what the miners talk to. The owner built a new XBT node with a
DATUM gateway (PATUM, pointing at Pyblock Wavicles) on a separate Linux laptop, and asked: "check the gbox
watchdog before I switch the miners". A read-only review found that gbox never reads or writes pool settings,
and that failover to a backup pool counts as healthy. The one coupling is indirect: the stall rule soft-restarts
a miner whose accepted-share counter is frozen for 5 minutes, so a gateway handing out much harder work, or
rejecting the worker login, would read as a stall and loop restarts.

The plan that came out of it: switch the miner gbox does not watch first, measure the share rate at the gateway,
and only then switch the watched one, keeping the old pool as pool 2. The unwatched box ran at 5 to 6 accepted
shares a minute with no rejects, well inside the 5-minute window, so the second box followed. gbox logged only
the miner's own restart from the pool change. No gbox code changed; the stall rule's dependence on the pool's
share rate is now a known assumption to revisit if pools change again.

## 2026-10-18, from the linux-node-seed project (session 14ebca09): the history rewritten to drop a first name

Not a gbox session. The owner keeps a firm line between this account and a real-name one, and decided that a
first name in the logs counts as a crossover. Asked what back-editing the public history would take, the agent
laid out two options: clean only the current files in one commit, or rewrite every commit, message and tag. It
recommended the rewrite because the repository was young and unforked, so this was the cheapest it would ever be,
and it was candid that a rewrite cannot reach copies already cloned or old commits GitHub still serves by hash.
The owner chose the rewrite.

The wording was settled first. "The owner" was already the house word, paired with "the agent", and fits nearly
every place the name stood: who decided, approved or asked. "The author" was rejected because the agent wrote
most of the code and text, so it would credit the wrong party. Pronouns were kept as they were.

How it was done: every blob in history that named the owner was rewritten once, by rule (sentence start becomes
"The owner", elsewhere "the owner", a dated attribution "(owner, date"), and the commits were rebuilt with
those blobs swapped in and the same rule applied to messages. All 240 commits and 30 tags were rewritten with
their dates kept. Checks before the force-push: no hit in any file of any commit, any message or any tag;
every removed line contained the name; the only code changes were one docstring and one test comment; 908 tests
green. Quoted commit ids in the current files were then mapped from old to new in a follow-up commit; ids quoted
inside older versions were left as they were, by decision, to keep the rewrite verifiable.

## 2026-10-19, session BA (787f1a7a) continued: the third full-power freeze, a self-restart with a fan burst, and the ladder plan's case

The owner, in the evening: "The SC BOX had a gap today. Look into it. How does the partly-reviewed improvement
plan relate to this?" Later: "fyi a fan spin-up event just occured on the SC BOX. Look into it. Currently shows
Error in red on the Gbox dashboard." Then "save everything for the night." Read-only; no code changed.

**The gap.** The miner stopped answering HTTP at 23:56 on 10-18 while the plug kept reading 147 W, full board
power. The watchdog logged "can't see the miner (the plug reads 147 W, a working miner)" and waited, as the code
says it must: a reading at or above idle watts vetoes the ladder with no timer. What ended the wait was not the
watchdog but the miner failing further: at 01:51 the draw collapsed to 16 W, the veto lapsed, the ladder started
from zero, two soft restarts timed out, the plug cycled at 02:02 and the box hashed again at 02:03. Loss 2 h 7
min, of which 115 min was the untimed wait. This is the third full-power freeze on record, after 19 h 38 min on
10-06 and 477 min on 10-11, and the first at 500 MHz on the 360 W brick, so the freeze is tied neither to the
550 MHz soak nor to the strong supply. That counts for the controller-board question. The two nights before were
busy as well: six power cycles in 37 hours, each of the ordinary hung-at-16-W kind recovered in about eleven
minutes, and no stall restart since the pool moved to the local gateway on 10-17, so that known risk has not
shown itself.

**How the plan relates.** The ladder design of 10-06 names this class in its time-to-cycle table: "controller
hung, no HTTP, at or above 100 W: never". Its recommended option makes the meter defer the cycle to minute 30
instead of holding it, which last night would have meant hashing again at about 00:29 instead of 02:03. The
agent checked the three code citations that matter for this class against the live 0.11.0 code and they hold;
the rest of the design is still unreviewed, the eleven decisions in its section 7 are unanswered, and the
planned reviewer pass on its citations has not run. The agent's recommendation, not yet answered: decide
questions 1 to 4 and 10 (the silent-class clock and the two prerequisite defects), let 5 to 9 wait, run the
reviewer pass, then build 0.12.0 in a worktree. The stated cost: a wasted cycle when a path is truly down with a
hashing miner behind it, which has not happened once on record against three freezes.

**The fan burst.** At 22:23 the miner restarted on its own after 20 h 19 min of mining, its longest run since
the outage. One sample was refused rather than timed out and the gap was 32 seconds, which reads as the mining
process and web backend restarting while the controller stayed up; the miner's own log shows the process start.
The fans ran at full speed for the first minutes, as every boot does, then ramped down; the draw sat a few
watts high while they did. No board resets, no hardware errors after it. The sixth self-restart since 10-06, the
second in three days; the cause is not visible from here.

**The red "Error".** The dashboard's own refresh had failed with something other than a network error or a
rejected session, which sets the badge to "error" and writes a red last-error line; both clear on the next good
refresh. The owner had not captured the text. It is most likely the backend answering something unparseable
during the 30 seconds it was down, and not the open login-wait defect, but without the text that is a reading,
not a finding.

**Left for the next session.** The owner's decisions on the ladder plan; the freeze and the self-restart are new
evidence for it. Nothing else changed.

## 2026-10-20, session BB (337f4b0e): eight hangs in an evening and an hour at a quarter of the hashrate

**The goal.** The owner: "see what's going on with the SC BOX. It's having a bad time in the last 6 hours. Any
new patterns?" Read-only; no code, config or service change.

**What the logs showed.** After an 18 h 33 min clean run (in the higher 162 W mode since the 10-19 self-restart),
the SC-BOX hung at 16:57 and then seven more times by 22:12, each the ordinary kind: no HTTP, plug at 12 to
36 W, two failed soft restarts, a power cycle, hashing again in about 11 minutes. Runs between hangs lasted 3 min
to 1 h 41 min; four hangs came 3 to 6 minutes after a boot, with the board at 44 to 48 C and the fans still fast,
so heat does not explain them. No full-power freeze and no watchdog hold. After the first cycle the draw went
back to about 147 W.

**The new pattern.** From 20:47 to 21:48 the miner hashed about 155 GH/s instead of about 630. Chips 1 to 4
counted nonces normally; chips 5 to 16 each logged about 3 in the hour. The draw stayed at 146 W and shares kept
arriving, so gbox recorded the hour as healthy: the watchdog has no hashrate rule, only frozen-shares and
no-answer rules. The miner's own log showed temperature-sensor failures at about 8 a minute for the whole hour
(526 for the day, the most on record; the previous high, 224, was the bad day of 10-11). The miner ended it with
its own restart at 21:49. The day's miner log also carries built-in self-test errors, addressing failures,
chip write failures and init failures. The agent's reading, unverified: twelve chips going quiet together with
sensor errors points at the hashboard or its cable rather than the controller, which weakens the case for the
replacement controller board.

**Options put to the owner** (recommendation first): leave it running and check the cycle cap in the morning (7
of 20 used by 22:05, cap likely reached around 05:00 to 06:00 at the evening's rate); switch it off and reseat
the hashboard cables as a cheap physical test; or record the findings. The owner chose to save everything for
the night. New item for the ladder plan: a low-hashrate rule, since a quarter-rate box looks healthy today.

**Addendum, 22:45: the cycle cap raised to 30.** After reading the evening, the owner: "let's increase the
cycles to 30 a day. Permanently. Give it a boost now." The validation ceiling in `gbox/config.py` went from 20
to 30 (the test's out-of-range value from 21 to 31), the second raise after 10 to 20 on 10-11. The live config
went to 30 cycles and 60 restarts, because validation requires at least two restarts per cycle. The agent's own
edit of the live config was refused by the session's permission checker as weakening a safety limit; the owner
made that edit by hand, after a backup. The service was restarted at 22:43 between hangs, with the miner
hashing. Its health endpoint then showed 30 / 60 with the day's 8 cycles and 16 restarts carried over, and
samples advancing. Cost of the higher cap: up to 30 power cuts a day on a box whose fault now reads as hardware.
That buys uptime, not a diagnosis.

## 2026-10-21, session BB (337f4b0e) continued: the night read, and 0.12.0 logs the line voltage

**The night.** The owner: "check overnight. I see Two W + P incidents, one around 23:05 and one around 00:40. Any
new insights?" Both were the ordinary hang (no HTTP, 19 W and 12 W, two failed soft restarts, a power cycle, 11
minutes each). After 00:39 the SC-BOX ran clean for more than eight hours: all sixteen chips even, no board
resets, no temperature-sensor errors at all after 526 the day before. Across all 107 power cycles on record, 81
fell between 17:00 and 05:00. The agent said that skew is weak evidence, because two bad days carry much of it,
and that gbox records neither the room temperature nor the supply voltage.

**The build.** The owner: "add the plug voltage logging." The HS110 already sent the line voltage in every
meter reply and gbox dropped it. 0.12.0 appends `line_volts` to `log.csv`, read from the same reply as the watts
through a new `Plug.meter()`, so there is no extra request; a driver that cannot read volts returns None. The
watchdog does not use it. Checked against the real plug before shipping: 122.5 V at 147 W.

**Verification, and a wrong call corrected.** The first test run was taken for a hang and stopped. It was only
slow: one test waits out socket timeouts for 61 s on main too, and the PC was short of memory at the time. The
first full run then had ten failures, all tests that pinned the column layout or the version: padding literals
in old-header migration tests, a fixture that built rows without the new key, and the page's version mirror in
`app.js`. None was in the new code. After fixes, 914 tests passed in a third full run. Shipped as v0.12.0 at the
owner's word ("ship it when the tests pass"). The watchdog ladder plan, which was to be 0.12.0, moves to 0.13.0.

**The owner asked** whether "hashboard cable" meant inside the SC-BOX. Yes: the agent's reading is a controller
board and one hashboard joined by a short cable, but no one has opened this unit, so that layout is unverified.

## 2026-10-26, session BB (337f4b0e) continued: the supply that tripped, and 0.12.1 cycles a box drawing nothing

**The outage.** The owner: "SC box is producing NO samples, for an hour. Check it out, get it going again." At
10:15:30 the draw fell from 147 W to 1 W with no hang before it. The new `line_volts` column answered its first
question: the line held at 123 V, so the house supply did not cause it. The owner saw a red light, and the
controller did not answer ping or ARP. The ladder sent soft restarts every six minutes. 0.10.0's rule read 1 W
with the relay on as a cord pulled out downstream and never cycled, so the box sat down 66 minutes. A cycle by
hand brought it straight back, with all sixteen chips hashing within two minutes. The agent's reading, which it
cannot verify from software: the miner's supply tripped and needed its input removed.

**Two launch mistakes, and a rule.** `gbox power cycle` needs a typed word on a real terminal, so the agent
opened a window for the owner. The first window opened while the owner was typing to the agent and took the
keystrokes. The relaunch broke because `Start-Process` dropped inner quotes. The third worked. Then the window
stayed silent for two minutes, which looked like a hang. The owner: "ensure you write an instruction to correct
the failure ... You made that mistake twice." AGENTS.md now has a section on it: ask first and open only after
"ready", run the bare command, warn about the wait, watch `events.log`, with a verified Windows form and
unverified macOS and Linux forms. The command itself now prints when power will be back before it goes quiet.

**0.12.1.** The owner: "build the 1 W power-cycle fix", then "ship it when the tests and review pass".
`power.unpowered_cycle_minutes` (default 10, 0 for the old never): once an outage with no load behind the plug
is that old, the rung cycles once, and the boot check adds no repeat. The alternative was to keep never cycling
and only alert, which the agent rejected because nobody may be watching. One cut costs a really unplugged box
nothing; more would fight an owner who unplugged it on purpose.

**What review changed.** A fresh-eyes reviewer reproduced a second cut in one outage. The once-only mark was
keyed on the episode, and a one-poll LAN or plug miss resets the episode. The mark is now cleared only by a
sample the miner answers, and a regression test replays the flap and fails on the old code. Accepted as they
are: a service restart mid-outage allows one more cut, within the daily cap, and the docs now say so; and a
meter glitch under 10 W can now cause one cut where it used to block one. That still needs the miner
unreachable and two failed soft restarts.

## 2026-10-26, session BC (3f5d8cff): the ladder decisions, two adversarial reviews, and 0.13.0 part one

**The goal.** The owner, picking up from BB: review the watchdog ladder plan and build the next release. The agent
read the afternoon first (clean) and then re-checked the 10-06 design against 0.12.1: its two defects (D1, a plug blip
restarts the ladder from zero; D2, an HTTP error counts as a silent miner) were still in the code, and three full-power
freezes were now on record (10-06 19 h 38 min, 10-11 477 min, 10-18 115 min). The owner: "go with your
recommendations on all of them", then asked for a second opinion first: "Ask Fable to review and analyze if there are
any hidden traps in any of these choices, especially for multiple miners. I'm buying a 2nd HS BOX ... Both HS Boxes
will share the single 1200W power supply at first."

**The first review** (a separate model, read-only) found three real bugs in the accepted design, not in the code: the
new 30-minute deadline would have cut a genuinely unplugged box every four hours for ever, overriding 0.12.1's
one-cycle rule; a clock carried across a PC sleep could cut a healthy miner on its first missed poll after waking; and
"deadline cycles do not count against the cap" could not be built on the existing counters without leaking back into
the cap after a service restart. For the shared supply it found that nothing in gbox knows one relay can feed two
miners: every cut would cold-start the healthy sibling, two watchdogs on one plug would ping-pong (a 120 s cut is
exactly the unreachable window), and every watt threshold would read the sum. The owner's answers: one plug for both
HS-BOXes, a Zigbee plug gbox cannot reach yet, monitor-only for now, fleet work deferred. Since gbox only speaks the
Kasa protocol, the shared plug cannot be armed by accident; the rule "no service gets a plug that feeds two miners"
went into the plan so the gate survives the driver work. Inrush was closed by the owner: the supply has a thermistor
bypassed by a relay once charged, at about a quarter of its rating.

**Pushback, both ways.** The reviewer wanted the gateway's behaviour on an internet loss measured before release; the
agent disagreed, because the release does not change what happens when the pool is unreachable. The owner widened the
question instead: the node, the gateway, Linux and the fragile USB-C dock under a laptop that gets moved can each fail.
A second review mapped that chain. Every failure that closes the miners' connection is already safe (on 10-21 the
miner failed over to its backup pool within a minute and gbox stayed quiet); the dangerous one, never yet seen, is a
gateway that keeps the connection open with no work, which gbox would answer with useless soft restarts. Its key
build point (the deadline must key on "answered nothing", never on frozen shares) was already how the code was being
written, and a test now proves a full-rate stall never reaches a cycle. The owner priced failover as near free, which
moved "tell me when a miner is on the backup pool" ahead of extra network paths. Tests on the gateway are set for the
next day. On the dock, the owner leaned to a dedicated USB-A gigabit adapter; the agent agreed, with the laptop's Wi-Fi
kept configured but off as a manual standby rather than a second live link.

**Built (0.13.0 part one, on a branch, not yet released).** A silent controller is cycled at 30 minutes whatever the
meter reads, again 30 minutes later, then every four hours, outside the daily cap; never a box drawing nothing, never a
controller that answers with an error, never on a clock that ran across a gap. A flaky plug no longer resets the ladder
(the test fails on the old code). A low-hashrate stretch gets a start and an end line and nothing else. A second
service cannot start on a data directory a live one uses. Tests written and run for the watchdog, config, pid file and
poller modules; the full suite, the docs, the version bump and a fresh review are the next session's.

**Deferred, with reasons.** The dashboard's login wait, which locked the page during the morning's outage (seen again,
first item of 0.14.0 with the banner and the backup-pool line); fleet management (until the coordinator); a gateway
witness for gbox (after the gateway tests say whether the open-but-idle case is real).

## 2026-10-27/28, session BD (33a688bc): the night read, a log row that could not tell two faults apart, and 0.13.0 through three reviews

**The goal.** The owner: "open gbox and check the machines", then, after the check: "What coding could you get started
on tonight?" The gateway tests planned for 10-27 had not happened ("I didn't do any gateway tests. future"); maybe
10-28, which the owner called a big day.

**The night read.** Both miners were hashing at the check. The SC-BOX had been dark to gbox for 15 hours: from 21:13
the web backend answered every settings read with an HTTP 500 (the failure seen the evening before), and from about
08:46 port 4028 timed out instead, all at a flat 146 to 148 W, its hashing draw. Whether it hashed through the night is
unverified; pool-side shares would settle it. 0.12.1 waited, as built. Then two low-power hangs in the afternoon
(28 W and 23 W), each cycled after two failed soft restarts and hashing within a minute, and clean since. The HS-BOX
had run ten days on one process.

**The finding that changed the plan.** The open question for 0.13.0 was whether a port 4028 timeout with the web still
up should count as an answer, which would keep the new deadline from cutting a miner whose 4028 alone had died. Reading
the sample code to answer it showed the question could not be answered from the logs at all: a sample reads 4028 first
and stops there, so a "devs 4028" error row says nothing about the web. The two earlier full-power freezes and the
morning's stretch all logged only that row. The agent had first told the owner it was a simple choice and corrected
itself. Its recommendation, accepted ("Yes"): ship the deadline as designed (a wrong cut costs about two minutes, a
missed freeze cost hours), and make the poller do one web read after a failed 4028 read and write the result into the
row, as a record only, so the next freeze settles the question. Also accepted: release tonight, but restart the live
service the next day when the owner can watch, not overnight before a big day.

**Three reviews.** The first fresh review of the whole release found four reachable defects, each reproduced: a freeze
during a pool outage was never cut, because the pool-down state could never clear at full power (the very case the
deadline exists for); a service restart or a PC sleep after two cuts brought back the 30-minute steps; a hold that
ended with the miner still silent was cut two minutes later rather than thirty; and the new guard against two services
on one data directory could refuse the live service after a crash if Windows reused its old process id, silently. The
agent also found that the old test for that guard checked against the live service's own port. The second review
confirmed the four fixes and found that the first had overcorrected (one slow log read during a long pool wait would
now cut a miner only waiting on its pool) and that the guard asked only the loopback address. Both fixed: two failed
reads in a row end a pool wait, and the pid file records the address the service listens on. Every fix carries a test
that fails on the code before it. A third, narrow review confirmed both, and found one more path: when the plug's meter
reading drops out during a pool wait (a plug blip; or a plug without a meter), an older rule clears the pool wait on a
single failed log read, and the deadline now acts on that. Each review had found a hole the previous fix left, so the
agent stopped there under the working root's stop-loss (a third fix to the same code in one session means a fresh
diagnosis in a fresh session), and did not merge or release. The full suite passed on the last commit (958 tests).

**Left out, on purpose.** The 4028-only case is still cut at 30 minutes; the web read gathers the evidence first. A
service that restarts mid-outage at full power before any pool evidence is seen can still cut a miner waiting on its
pool (an older gap, noted). After a service restart the back-off counts every cycle of the last day, so it may wait
longer, never less. The live restart, and the config change that goes with it (`upstream_restart_hours` 0), wait for
the owner.

**The next morning (10-28), same session.** The owner: "It has had a bad morning. Anything now?" The SC-BOX went dark
to gbox at 04:14 for 202 minutes, every sample an HTTP 500 from the web backend at a flat 147 W, with no good sample
inside; then its draw collapsed, a supply-trip cycle at 07:52, and four low-power hangs before noon, each cycled and
hashing again within a minute. The finding: the dark stretch was an HTTP error, which 0.13.0 counts as an answer and
never cuts, so the release as built would also have waited it out. Whether hours of HTTP 500 at full power should
count as silence goes to the owner before release, with the open review item. The owner settled it from the pool's
own view within the hour: both miners hashed steadily until about 07:30, and the dips after it match the hangs. The
HTTP 500 was the web backend failing while mining went on, so the rule that never cuts on an HTTP error stays. Reading
the sample code again showed gbox had the hashrate all along: port 4028 is read before the settings call, and the
failed settings call threw the whole reading away. Proposed for after 0.13.0, not built: keep that half sample; cycle
straight away when an unreachable miner draws far below hashing power, since no soft restart has reached a miner in
that state since September; and log the web-backend failure as an event without acting on it.

## 2026-10-28, session BE (760489e0): the last hole closed, 0.13.0 released and live, and a gateway that saw everything

**Goal.** The owner: "pick up gbox and go". The plan from BD: fix the third review's item, review it fresh, release,
and restart the live service only with the owner watching.

**The fix.** One rule now decides when a pool wait ends: two failed log reads in a row. The older hold had cleared the
wait on one, and the deadline then cut a miner that was only waiting on its pool whenever the plug's meter reading
dropped out. The agent's first version also made the soft-restart ladder wait for the second failure; an existing test
caught that as a change to the 09-21 behaviour, which was not the bug, and the fix was narrowed to the wait alone. The
new test fails on the code before it. The five probe scripts from BD were run against old and new code and diffed:
only the bug's cases changed. A fresh reviewer confirmed the deadline's gate is unchanged in every other state (192
combinations by brute force), found nothing blocking, and noted a side effect: the "pool unreachable" line is no longer
repeated after each flaky read, and an `upstream_restart_hours` timer now actually runs its length on a meterless plug
(moot here, set to 0 in the same restart). Full suite 960 OK. Merged, tagged v0.13.0, pushed.

**The restart.** The owner, after a night of hangs: "OK to restart the service now." The agent read the evening first:
three hangs, and at 23:10 two cycles in a row that the controller did not come up from (12 W, silent), the boot check
cycling once more and then handing over, and a third cycle by the ladder that worked. Then the config change, the stop
by pid file, the start from the Startup script; health showed 0.13.0 with samples advancing and the counters carried.

**The HS-BOX question.** The owner saw the HS-BOX down for an hour to an hour and a half, hashing again. Its uptime
showed no restart at all (266 h, exactly a day more than the reading the night before), no failover to the backup pool,
one work-fetch failure in eleven days, and its own log showed shares accepted by the local gateway with no gap over
three minutes from 13:26 to 23:40. The one hour without new-block notices (19:17 to 20:17) looked like the answer until
the gateway's log showed the chain itself had gone an hour between two blocks. The gateway kept both miners connected
all day except during two SC-BOX hangs, logged no warning or error, and through the SC-BOX's 202-minute HTTP 500
stretch that morning held two clients at full hashrate: independent proof, from our own machines, that the box mined
on while its web backend failed. What the gateway's log cannot show is its link to the pool; it records nothing about
it. So whatever the owner saw in the pool view sits upstream of the house, or outside the log's window, and the time
of the gap is the open question.

**Left out.** Proposals A and B (keep the half sample; cycle at once at low draw) are 0.14.0, session BF, state table
and Fable review first. A reviewer's aside, unrelated to the fix: on a meterless plug with the deadline off, the ladder
kept soft-restarting and never reached a power cycle in two hours; noted, not diagnosed. A small wording bug: the
"restarted after" line after cycle #10 named cycle #8.

**The HS-BOX question, answered.** The owner then sent a screenshot of the factory page's hashrate chart: flat at zero
for two hours, then normal. The miner's own history, the endpoint that chart is drawn from, read a minute later with no
zero in it. The page's code showed why the two could differ: it fetches the history once when it loads, stamps the
points with the browser's clock, and after that keeps its own copy in the tab, one point a minute. The agent suggested a
reload; the owner reloaded and the line was full. It was the tab. Lesson for anyone reading these miners: the factory
chart is a picture held by one browser tab, so reload it before believing a gap in it.

## 2026-10-29, session BF (7cb5c513): a login the miner would not take, a page that would not let go, and sickly hashing

**The goal, in the owner's words.** "Look at what happened overnight. It wasn't hashing for hours, AND the Login is
still stuck. log in -> Failed to fetch." Then: "At a minimum, I want to be able to dismiss the login window when it's
'stuck' like this, because it blocks the graphs underneath. Think hard on this."

**The night.** Four hangs, each cycled. Between two of them, for about four hours, only 4 of the 16 chips produced:
about 165 GH/s at full power draw. The 0.13.0 low-rate rule logged it and, as decided, did nothing else.

**Pushback that found the flaw.** The agent first suspected login slots, then a stale password; both were wrong, and
the owner said so plainly: the same password, typed or saved, unlocked the factory page every time and never the gbox
box. "It's structural to the modal operation. Find the flaw." The miner's own web log answered it. The token is one
fixed string, but the miner keeps a logged-in state behind it: the factory page's Lock, or a reboot, makes it refuse
the token to everyone until anyone logs in, and then the same token works for all again. Separately, the miner's
login itself failed with a bare 500 for an hour after a restart, while logins from its own page in a browser went
through; nothing the agent varied (password, headers, cookies) changed that, so the cause stays inside the firmware.
Those 500s carry no CORS header, so the page could only ever say "Failed to fetch". And gbox made it worse: after three
refusals the page threw its token away, a token a new login would only have handed back unchanged, and opened a
login box with no way out, in front of the charts and the Hold button.

**Decisions (owner).** Build the page part now as 0.13.1; the service part (the page takes the token from the
service, re-login back-off, event lines, Off/Cycle saying why) goes in 0.14.0 with A and B. Delete the saved miner log,
which held the pool user strings.

**Built and verified.** 0.13.1 keeps the token on refusals, shows a banner with the time the refusal began and keeps
polling, lets the login box close (x, Esc, "not now") and stay closed in the tab, gives up a login after 10 s and
explains failures in sentences. Checked with unit tests that fail on the old page, then in a headless browser driven
from a stdlib script against a stand-in miner taught to fail exactly as the real one did (refuse the token, answer the
login with a bare 500): ten steps, all passed. A fresh review found one gap the agent had opened: with the token
never deleted, a control that needed the miner hit the refusal and only flashed an error; it now opens the login
box. The browser-checker subagent could not run the check: the only browser attached was the Mac's, which cannot
reach a test server on the PC.

**Sickly hashing.** The owner asked for a rule that acts on weak hashing, with a floor "just above 0, about 10% under
one chip's rate at the lowest clock we've ever run", because a quarter-rate threshold "sets up for the next missing
hours". A scanner read every log since September: the sick state is unmistakable (1 to 4 chips, 8 to 36% of the
clock's normal rate, 7 minutes to 4 hours, shares still accepted, so the frozen-shares rule missed the long ones),
and a healthy box never spent even two samples in a row under half its normal rate. Every spell that ended in a
restart or cycle came back healthy within about a minute and a half and stayed healthy.

**Proposal and decision.** A soft restart when, for five minutes after the settle gap, every sample sits under seven
chips' worth at the current clock, the window's middle value is above the owner's floor (36 GH/s: one chip at
500 MHz, 40.4 GH/s, less 10%), and accepted shares are still rising. The last condition is what keeps it apart from
the frozen-shares rule. At most two restarts per weak spell, then log only, so a chip a restart cannot fix does not
eat the daily cap; it never reaches the power rung. Replayed over every log, it fired 10 times: 8 real spells (last
night's would have been restarted at 02:05 instead of running four hours at a quarter rate), 2 slow warm-ups that
recovered on their own at about 17 minutes, none during healthy running. The alternative was to hold it for the 0.14.0
state-table review with A and B; the agent leaned to shipping it alone, sooner, because it touches nothing A and B
change. The owner adopted the rule as proposed, as 0.13.2, next, and approved merging, tagging and pushing 0.13.1.

## 2026-10-29, session BG (42f9ab84): the weak-hashing rule built, and the review that found it could never fire

**Goal, in the owner's words:** "open gbox, read STATUS.md, build 0.13.2 per the brief". The brief, written at the end
of BF: soft-restart a miner hashing weakly while shares flow, at most two per weak episode, without changing any other
rung, and propose when an episode ends.

**Design before code.** The agent wrote a state table and four choices of its own, and sent them to a fresh reviewer
before writing code. The choices: the rule is per model (the numbers come from one SC-BOX's logs, so other models get
none, as `absent_signature` was earned); every sample in the window must be at least five minutes into the miner's
run, which the replay assumed and the early end of the power settle gap does not give; the old log-only keys retired;
a patch bump. The numbers went into their own table in `models.py` rather than the model profile, which `/api/health`
serves, so the HTTP API did not change. The review found one blocker. As first drawn, an episode ended after five
healthy minutes, so a board that came back after each restart and relapsed 20 minutes later would start a new episode,
and earn a new pair of restarts, every time, all taken from the 60-a-day cap the hang rules need. An episode now ends
only on a healthy window that comes at least an hour after its last weak one. The same review moved the rule out of
the pool-wait path (rising shares already prove the pool is up, and going through it could have written "pool
unreachable" while shares flowed), made a missing clock or one under 500 MHz end the judgement instead of a guess, and
put the limit inside the rule so the idle path still runs.

**Built and checked.** Tests first, against the fake clock. Writing them turned up a gap the table missed: a hold
ends on two hashing samples and clears the stall rule's window but not the new one, so samples taken during a hold
could finish a weak window just after it. The weak window now starts after a hold's end too. A replay fed every
rotated `log.csv` since September (151,000 samples) through the built class itself, not a copy of its logic: ten
episodes, a first restart at each of the ten moments the BF study predicted (one four minutes later), none in healthy
running, never more than two in an episode.

**The review that mattered.** A second fresh reviewer, on the diff, found that the rule could not fire in the
service at all. The poller stamps its two calls to the watchdog with two reads of the clock, the rule matched them
exactly, and the real clock moves between the reads. The tests' fake clock does not move, and the replay passed one
stamp to both calls, so every check the agent had run passed on code that would have done nothing. Fixed both ways
(one stamp, and a match within half a poll), with a test whose clock moves between the calls and a poller test that
checks the stamps; both fail on the first build. The same review found smaller things, all fixed: a NaN counter
would read as rising; seeding back only 24 h would hand a fresh pair to an episode weak for over a day; a wrong
reason for the 500 MHz floor in the comments (the ceiling scales with the clock; the real reason is that no rate
was ever measured under 500). Security pass, once at feature-complete: nothing new reaches the network or a file,
the new event lines carry only numbers, the new pattern is not catastrophic.

**A third look, at the fixes.** A fresh reviewer confirmed all five and found one consequence of the third: with no
24 h limit on what is read back, an episode at its limit whose box then went off for days, never seen at strength,
would come back weak after the next service start and get nothing, ever, because every weak verdict renewed the hour
the episode needed to end. The same trap existed without a service restart, after any hang or off period over an
hour. The agent chose, and states here for the owner's review, that weakness coming back after an hour with no weak
verdict at all is a new episode, with its own "ended" line. Continuous weakness and quick relapses stay one episode;
the rule can no longer go silent for good, which is the failure the release exists to stop. Two tests for it fail on
the previous commit. The replay did not change.

**Lesson recorded.** A test double that is more regular than the real thing (a clock that never moves between two
calls) can make a whole feature look finished. The replay shared the blind spot because it was written by the same
hand as the tests.

**Left out:** an end-to-end run of the real poller against a weak fake miner (the moving-clock test and the poller
stamp test cover the gap that was found); 0.14.0 (A, B, the service login) stays next.

**The owner raised the limit to 3 (same session, after the build).** Asked what "episode" means, then: "I feel like
max 2 restarts/episode might be a little low. Suppose we made it 3. what does the history say about net loss of
hashing time ... My bias is always maximizing hashing uptime." The agent's answer from the BF rate study: seven
real weak spells since September (about 5.4 h at 8-28% of normal, roughly 4 h of full-rate work lost), and every
one ended at the first restart or power cycle, back over 80% at 1.3 min of uptime with no relapse in 2 h. So
history cannot tell 2 from 3; the limit was never reached in a real spell. The argument for 3 is the asymmetry: a
restart costs a weak board seconds of full-rate work, a spell can last hours. The argument against: a slow
warm-up (twice in seven weeks, ~17 min) can be interrupted once more, and a restart can leave a board worse. Options
were 3 as default and ceiling, 3 as ceiling only, or keep 2; the agent recommended the first and the owner chose it.
Default and ceiling of `watchdog.weak_restarts` are 3; two tests fail on the previous commit; a fresh reviewer
found no defect.

**Released (same session, at the owner's word "do all 4").** Fast-forward merge, tag v0.13.2, push, live service
restarted through its pid file and the Startup launcher; `/api/health` read 0.13.2 with samples advancing, the
24-hour restart and cycle counts carried over, and the miner kept hashing through the service restart. The worktree
and branch were removed. The owner asked for a plain-language explainer of the rule, the episodes and the limit;
it was published as a private page outside the repo. Next in line: read the first weak spell the release sees,
then 0.14.0 (keep the half sample, skip soft restarts at low draw, the service side of the login fix).

## 2026-10-29, session BH (9ea03052): the 0.14.0 design on paper, and what the numbers did to it

**Goal.** "open gbox, continue." The night on 0.13.2 had not happened yet (the service was 30 minutes old), so the
session took the second item: the 0.14.0 design (A keep the half sample, B skip soft restarts at low draw, the
service side of the login fix, two small bugs) as a state table plus incident replays, reviewed once before any code.
The owner: "Run the most appropriate model on the agent for this task."

**How the work was split.** Two Sonnet scanners read the logs (four incident timelines; the evidence behind B over
151,593 de-duplicated samples), and one Opus agent mapped the watchdog from the code into a state table with
`file:line` citations, the deltas, the interactions and the replays. The review went to Fable, kept apart from the
drafting so it stays independent. Two process slips: both scanner briefs asked a read-only agent type to write files
(the main session wrote them from the reports), and one scanner ran into its turn cap before reporting.

**Findings that changed the design.**
- **B shrank.** A normal reboot (a self-reboot, or a soft restart that worked) dips to 2-27 W for one or two samples,
  so the proposed 2-minute confirmation would sit on top of healthy reboots; the data supports about 5 minutes. At 5
  minutes B coincides with the existing 5-minute power rung and only removes "two failed soft restarts first". The
  ladder already cut most low-draw hangs at 7-8 minutes, so B saves about 3 minutes a hang, not the 9 estimated on
  10-28. 208 soft restarts to an unreachable miner have failed, none has worked since 09-21, but three were followed
  by a reboot within four minutes.
- **A grew.** Six readers of the `http` column (the watchdog, markers, series, trials, uptime and the page) test for
  exactly `ok`, so a half row would read as a failure everywhere unless all six change. A must also cover a failed
  chip read, which comes before the settings read.
- **A has a side effect.** With the half samples counted as answers, the outage clock starts when port 4028 dies, not
  hours earlier when the web backend began to fail; the no-load rule's 10 minutes then really run, and a refused rung
  is only asked again at the next soft restart. On the 10-28 supply trip that would cut about 5 minutes later than
  0.13.2. Fix: re-ask the no-load rung on every dark sample once due.
- **A code gap no note recorded:** at the 60-restart cap the normal power rung can never fire, because it waits for
  two failed restarts that are never sent. B closes it for low-draw hangs.
- **The replays put the release in proportion.** 0.13.0's deadline cut is worth 94-457 minutes on each full-power
  freeze and is already live; 0.14.0 adds about 20 minutes over the four incidents and changes no cut counts. Its
  value is visibility (a web-500 night shows as hashing) and the login fix.
- **Corrections:** the 10-29 morning's failing logins were not the service's (its requests were accepted throughout);
  a watts reading of 0.0 is a plug that answered with nothing drawing, a failed plug leaves it blank; the 09-20 17:13
  stretch at 2 W was a dead hashboard on an answering controller, cured by a soft restart, so no low-draw rule could
  have cut it.

**Format pushback from the owner.** The 6,500-word markdown draft was unreadable for the owner ("I cannot read that
as MD file"). It was rebuilt as a private HTML page with the three real decisions highlighted and timelines for two
of them. Standing rule from here: any plan over one or two pages, or with a table or diagram, goes to the owner as an
HTML page built from the markdown working file.

**Decisions (the owner).** Q1 yes: B still sends one soft restart at the 2-minute verdict and cuts at 5 minutes if the
plug answered and read 10 to under 100 W throughout. Q6 "a definite yes": the weak-hashing rule counts half samples
and may restart on them. Q12 yes: the no-load re-ask. Build 0.14.0 as planned, after one Fable review. The other
nine questions were presented as the agent's calls with a recommendation each and drew no objection; they are
adopted, not individually confirmed. Bug 2 (endless accepted restarts on a meterless plug in a pool wait) gets a
probe before any ladder change.

**Left for the next session:** the first night on 0.13.2; the Fable review's findings; then the build.

**The Fable review (same session, after the owner went to bed).** Verdict: ready to code after fixes, no redesign.
Three findings would have shipped a wrong ladder if coded from the design's words: B could power-cycle a miner that
was only waiting on its pool, because a single failed log read already lets a soft restart through in a pool wait
and B removed the accidental guard (two failed restarts) that kept it from becoming a cut; the Q12 re-ask, built
"like the idle path", would never run, because the no-load rule's own message latches the flag that path checks; and
"B replaces the two failed restarts" read literally would strand every hang outside B's band until the 30-minute
deadline. The first two were confirmed in the code by the main session. Also found: B could cut a restart the owner
pressed by hand, and replay 4.4 was 2-3 minutes early, which turns Q12's result from slightly worse than 0.13.2 into
level or better. All were written into the design as amendments; one is the owner's to decide (accept that B's
5-minute cut can land, 3 times in 208, on a restart that took effect late; recommended: accept). The lesson matches
BG's: the drafter's plain-language rules were right in intent, and the gaps sat in how they would meet existing
flags in the code, which a reviewer reading the code found and the drafter, writing from it, did not.

## 2026-10-20, session BA (787f1a7a) continued: the two power levels written down (reconstructed 2026-11-01 by session d9dccf77)

Reconstructed from BA's transcript on 2026-11-01, because the 10-20 part of BA never reached this log. BA wrote
the page and the log entry was missed. The owner asked to find the record and log it.

**The goal.** At 11:23 EDT on 10-20, after a morning status read, the owner asked: "note this but don't overwrite
the top status for what to do next", then "Write this table above into a new HTML doc that shows power and speed
combos... SC BOX operating at 2 different power levels at the same speed and hashrate. There's a hidden 'mode'
that flips but no adequate explanation has been found." The owner calls them modes because the behavior repeats,
yet no firmware bit or setting selects it, and the flips look random. The agent asked no questions.

**Method.** An awk pass over the service's `log.csv`, hashing rows only, grouped by day and clock, 10-01 to 10-20,
with groups of at least an hour. Days were called low or high by comparing means at the same clock on the same
supply. That was a judgment against the table, not a detector. Earlier instances were quoted by date from the
status file and this log.

**Findings.** The cleanest case: at a self-restart of the mining process at 22:23 on 10-19, 147.2 W became
161.0 W at 500 MHz and 0.41 V on the 360 W brick. Fans were 1,216 against 1,212 rpm and hashrate was 640 GH/s in
both. The board was 3.7 C warmer, and efficiency went from 230 to 252 J/TH. The same split shows at 525 MHz
(about 157.6 against 169.9 W) and at 550 MHz (about 166 against 176 W). Six instances are on record since 09-14,
on both supplies. Ruled out: fans, chips dropping out, the meter (the board temperature agrees), a single supply,
and restarts as the only trigger. Still open: what flips it; whether the core voltage differs, which the firmware
cannot show because its voltage field is a setpoint echo; and whether the levels differ in error rate.

**What happened to it.** The page, `docs/sc-box-power-modes.html`, was written to the main checkout and never
committed or published. Twelve later status blocks note it as "still untracked (from BA)", and none extended or
corrected it. On 2026-11-01 the owner decided it belongs in the reference. Its findings now sit in the notebook as
a dated section and in the reference as "Two power levels at the same clock", on the `docs-reference` branch. A
matrix row and an open question were added too. The data runs only to 10-20; whether the high level held after
that was not checked in this reconstruction.

## 2026-11-01, session d9dccf77 (no letter): the overnight clock jump, gate 3 planned, and the controller reference

**The goals.** The owner, in the morning: "open gbox, see what happened overnight, why a gap in graphs (maybe DST
shift) and how the clockrate got upshifted from 500 to factory default 725 at 06:17 EST... Who messed with the
clock?" Later: "Write or extend 'how the GoldShell BOX series controllers and APIs actually work' ... in a Docs as
Code .md ... making it more accessible to humans. Think about how it would be presented and consumed by humans and
LLMs."

**The clock.** Nobody changed it. The controller hung at 500 MHz at 05:57. The 06:09 power cycle brought it back on
preset 0 with `manual=False`, so the firmware itself dropped the manual plan at boot. This was after more than 20
clean cold boots, and the cause is unknown. The graph gap was the DST fold: timestamps are naive local time and the
repeated hour drew on top of itself. No samples were lost. The owner chose to keep the box at 725 for at least
24 hours to see whether it holds the higher clock, and the agent is not to set it back.

**Decisions for 0.14.0.** Gate 3 adds a clock watch and a sticky target clock in a small file in the service's data
directory, which only the service writes. A restore to that target is off by default, one attempt per restart and
at most six a day. The owner approved amending the "no clock-changing endpoint" rule for exactly that restore; the
amendment lands with the gate 3 code. Timestamps with UTC offsets follow in 0.14.1.

**The reference.** A strategy read by a second model (Fable) shaped it: a `docs/reference/` set about the miners,
not about gbox. It has an index with safety rules first, then a model-by-firmware matrix, and pages for the HTTP API,
settings and power plans, port 4028, behavior and failure modes, and off-LAN traffic. Every fact carries one tag:
verified, reported, unverified or contradicted. Each section links to the notebook paragraph that earned it, and
`llms.txt` indexes the set. The owner decided: GitHub Pages renders the Markdown, an HTML artifact is the owner's
reading copy only, PyPI publishing under the project's own account comes later, and the MCP server comes after
0.14.0, behind a CLI `--json` and an agent skill. One outreach post goes to the community where the owner already
takes part, not to the large social sites.

**Findings that changed the docs.** The notebook and two guides said a manual plan survives a power cycle. The
morning's reading contradicts that, so the claim is tagged contradicted, labelled as one observation, and softened
in the guides. The stock UI's Save always writes `manual:false`, so any Save reverts a tuned clock; that warning now
heads the settings page. A fresh reviewer pass found six tags that overclaimed or misfiled facts, among them SC5 Pro
II facts from another owner's capture marked verified, and a security-note sentence the evidence contradicts. All
six were fixed. The owner confirmed that the HS-BOX data comes from the owner's own unit, so its verified tags
stand.

**The power-modes page.** The owner identified an untracked page as session BA's 10-20 analysis and asked for it to
be folded in. Its findings are now in the notebook and the reference, BA's missing log entry is reconstructed
above, and the page itself was deleted. The owner's position, recorded in both places: the cause of the two levels
remains unknown, the level may flip at any time ("mode flipping"), and it stays of interest for analysis on demand,
with no known way to discover the cause.

**Verified by:** a link check (89 links, 0 bad), the style checker on all six pages, a leak grep on each commit, a
syntax check of the reading copy's script, and a parse of its embedded pages. The reading copy was not seen in a
browser, because none was connected. Left out: the matrix is still mostly untested, which is the honest state with
one SC-BOX supplying most of the evidence. A study of the two HS-BOXes was proposed to fill those cells.

## 2026-11-01 evening, session d9dccf77 continued: an untested claim, versioned reading copies, and the HS-BOX study decided

**An old claim with nothing behind it.** The owner pointed out that the fan values in the power plans (90 in the
plans gbox writes) had never been investigated. The notebook said flatly that they are ignored, and the reference
had copied that with a verified tag. Traced back, the sentence dates from the first commit, with no test on
record. Even the unit is unknown: the presets carry 70, gbox's plans 90, the HS-BOX's own plans 50. The docs now
say so, as a dated correction, and the question is open question 7. The owner also wants one more controlled test
of whether a manual plan survives a clean power cycle, after the 24-hour run at 725.

**Which reading copy is this?** The owner was refreshing the reading copy and could not tell versions apart. The
build now stamps each copy with a version number that matches the artifact's version, the build time with its
UTC offset, and the commit it came from, including whether that commit is pushed.

**The HS-BOX study.** The owner was troubled by the untested cells in the matrix. The agent pointed out that the
SC5 Pro II and SC Lite belong to other owners, so no study here can fill those columns, and proposed a dash for
"no unit on hand" so the matrix reads honestly. For the two HS-BOXes on the LAN (hardware 10.10.SA, received
2026-09-25 and the source of every HS-BOX fact so far, and 40.40.HA, in service since 2026-10-31) it proposed a
study in five phases: a paced read-only probe tool, a sweep, a passive watch, a few owner-present writes, and a
write-up that splits the HS-BOX column in two. The owner accepted the recommendations: read-only contact
approved, writes without the soft restart for now, the dash, and the sweep before any experiment that changes a
box.

**A fan, and the headroom question.** The owner added a 120 mm exhaust fan to HS-BOX #2. A port 4028 read showed
72 to 59 C on its sensors and its own fans slowing from about 1,400 to 900 rpm, at the same clock and voltage,
while HS-BOX #1 stayed at 58 C, so the room did not do it. The hardware-error rate showed no measurable change in
a 10-minute window. The owner then asked whether the slow fans leave too little headroom for the planned
fan-slider test. The agent's answer: with temperature control off, the slider likely sets the speed directly, so
the main test does not depend on the current speed. Unplug the extra fan only if the first pass shows nothing,
and never while the temperature switch, possibly the overheat cutoff, is off. The slider has sat at the top of its
range all along while the fans ran at 900 rpm, so the slider does not force a high speed with temperature control
on. The owner chose that order.

## 2026-11-01 21:12 to 2026-11-02 04:58 EST, session 6d76022a (no letter): the HS-BOX probe tool (reconstructed 2026-11-02 by session 25a2ab43)

*This session never wrote a checkpoint. Reconstructed from its transcript, its two briefs, its evidence file and
the branch history. Why it was missing is told in the 25a2ab43 entry below.*

**Goal.** "Read the gbox STATUS.md top block and PLAN.md, then write the phase 1 brief (HS-BOX probe tool, no
miner contact) and restate the task before acting." Phase 1 of the HS-BOX study: a paced, read-only probe for
the two HS-BOXes, tested only against the fake miner. Done when the tests pass and a fresh reviewer has read the
request list.

**Questions and answers.** The agent asked three, each with a recommendation: put the tool in the repo as
`tools/hs_probe.py` rather than in the plans folder; have a Sonnet executor build it rather than build it in the
expensive session; run the security pass once, at feature-complete. It also pointed out that the study plan still
said the sweep runs after the fan test, against the revised order. Owner: "1. Agree. 2. agree, delegate. 3. OK at
the default time. Yes, revised H4 is OK, fix the plan. go".

**What was built.** A stdlib script with a fixed list of 21 reads: five port-4028 commands and sixteen HTTP GETs,
including `/mcb/protect` and `/mcb/defend` as GET only. One request in flight, at least 10 s between starts, no
retries, abort after three failures in a row, refuse to run against the box gbox already watches, captures
outside any git tree. The fake miner grew a study mode and synthetic HS-BOX fixtures. The executor reported 20
tests passing.

**Three reviews, and a redesign instead of a third patch.** Review one found the request list safe and six
redaction and guard gaps; all six were fixed with failing-first tests. Review two found the log scrubbing still
leaking in new shapes: single quotes, `key=value`, unfamiliar field names, escaped quotes, URL-encoded values. It
also found over-redaction, where one echo of `{"key":"temp"}` blanked every "temp" in every capture. The agent
stopped patching under the repo's stop-loss: pattern-scrubbing free-text logs cannot be made complete without
knowing the real firmware's echo format, which nobody has captured yet. It offered three options: drop whole log
lines that carry any credential-like word (recommended), a third round of patterns, or keep the logs raw and read
them by hand. Owner, after five hours away: "go with Option 1". The only change the agent made was a short list
of harmless phrases, so the useful "Check Token Error" line survives. A fresh Sonnet agent rebuilt the log path
that way: the new tests failed first (7 failures, 2 errors), then 33 passed. A third review called it ready.

**Left open at its end.** Four latent gaps: two small, two depending on firmware formats nobody has recorded. The
merge. The owner's word on whether three reviews count as the security pass. The checkpoint, which its last reply
promised "after that". The owner never came back to that window.

## 2026-11-02 04:36 to 11:42 EST, session 156add8a (no letter): an Output panel designed (reconstructed 2026-11-02 by session 25a2ab43)

*This session wrote a STATUS note but no evolution entry. Reconstructed from its transcript and its design file.*

**Goal.** With the SC-BOX on its 725 MHz run, the owner asked for "a new 'Uptime %' panel at the top of the gbox
page, after Power". The windows: since the last real clock change, 6 h, 24 h and 7 days. The owner also wanted a
look back over the history, and the design should work for "2 or maybe 3 boxes". "Give me a proposal. We'll
talk in the morning."

**Reframed, and why.** The agent proposed measuring output rather than uptime. A miner can be up and hashing at a
third of its rate, and the owner's real question is what a clock setting delivers. So the panel shows:
- effective hashrate, counting downtime as zero
- strict hashing percent, time at or above 80% of healthy
- time not hashing
- a comparison of settings with a break-even line

Four questions, answered "1 summary on top, 2 yes, 3 yes, 4 strict":
- the new panel is the summary and the old Uptime section stays as detail
- compare clock settings
- show per-watt figures
- count hashing strictly

**Findings.** A scanner study of about 1,340 hours of logs found 725 MHz delivering the most effective hashrate,
858 GH/s against 693 at 575 and 637 at 525. It also hangs far more often: about every 3.8 h, against every 9 to
15 h at lower clocks. Voltage confounds the 525 and 550 runs. A builder check moved the break-even comparison to
575. Then the owner noticed something in the existing page. The Power tile sits alone on a second row at any
width over about 1,200 px: nine tiles in an eight-column grid since 0.4.0, an accidental responsive bug. The new
tiles fill that row.

**Decided (owner, 2026-11-02):**
- power losses and owner holds are left out of a setting's score and shown beside it
- a setting is clock plus voltage
- it ships as 0.15.0, after 0.14.0 gate 3, reusing gate 3's clock-change detection
- three output tiles fill the second row, and "Settings compared" is its own section

**Not built:** nothing was committed. The study figures came from the scanner's run and the session did not
re-run them. The session ran at the same time as session 6d76022a and never knew of it, because that work was in
no file it read.

## 2026-11-02 midday, session 25a2ab43 (no letter): two sessions missing from the record, the probe closed, 725 kept

**Goal.** The owner: "write the history of the work that didn't go into status. Find out WHY it didn't go into
STATUS.md and propose a reliable fix so that doesn't happen again. Does it mean that session and work didn't go
into the log and narrative, either? Fix that." Then close the probe tool and compare the clocks.

**How the gap was found.** The status file's newest block still listed phase 1 as not started. The repo listed a
locked worktree with ten commits of probe work that no file mentioned. Scanners read both sessions' transcripts.

**Why it was missing.** Session 6d76022a finished its work, asked the owner three questions and wrote "After that,
I'll write the checkpoint". The owner never came back to that window, so it never wrote one. The checkpoint rule
says to write the status doc after the final action. A session that ends by waiting on the owner reads that as
"later", and later never came. It was not a context or compaction problem: 177k tokens, no compaction. Session
156add8a ran at the same time. It wrote a STATUS note but no evolution entry, because the evolution rule is tied
to "the checkpoint" and a mid-session note did not count as one. Nothing on this machine checks either rule, and
with many sessions left open at once, sessions rarely "end". A proposal for a mechanical check went to the owner.

**The probe, closed.** This session re-ran the tests rather than trusting the evidence file. A fourth, fresh
review called the probe safe to send: every request a read, pacing enforced, token never on disk. It found one
medium gap, a wallet or network name in the system log reaching disk when the learning reads had failed, and two
low ones: the host string could bend the request path, and the watched-host guard compared strings. A Sonnet
agent fixed all three test-first. The probe needed a hidden HTTP-port option for the fake miner, since a port in
the host is now refused. Probe 40, API 30 and server 147 tests pass.

**725 against 500.** Over 30.5 h at 725, against 368 h at 500 since 10-16, effective hashrate (downtime counted
as zero) is 839 against 577 GH/s, 45% more. The cost: 14 hangs a day against 5, and about 1.7 h a day not
hashing. It would take about 8.6 h of downtime a day before 725 fell to 500's output. Energy per effective
terahash is about the same. The owner: the clock stays at 725 "unless and until the crashes become intolerable or
cost too much effective hashrate."

**Decisions, and the fix.** The owner said yes to all four: merge the probe, count the four reviews as its
security pass, push, and build the whole fix. The owner also asked that the "written last" wording be changed,
since it is what invited the deferral. The probe was rebased onto main and fast-forwarded. One test was changed
from a real LAN address to a neutral one before the push. The rule in the root instructions now reads "Write
before you wait": a reply that hands the owner a decision first updates the session's status block and
evolution entry, and never promises the checkpoint for later. Two hooks on this machine enforce it.
- **At the end of every turn:** a session that touched a project without recording it is sent back once.
- **At the start of a session:** branches and worktrees that the status file does not mention are listed.

Both hooks were built by a Sonnet agent with tests. Replayed against 6d76022a's transcript, the end-of-turn
check would have blocked it. Run against this session, it blocked too: the status block was older than the
merge. That is the intended behaviour.

**The first sweep.** With the probe merged, the owner authorized phase 2. The probe takes the web password only
from a hidden prompt, so it never passed through the chat. The owner typed it in two windows the agent opened.
The second window waited for the first run to finish, which kept to one box at a time. Both boxes answered 19 of
21 reads, and the same two endpoints failed on both with HTTP 500, as on the SC-BOX. The agent's own leak check
found nothing outside the redaction markers. The boxes run the same firmware and match on almost every read. The
difference is radio: the newer box has WiFi, enabled as an access point, which the older one lacks. An access
point on a miner is a second way onto the miner network. Whether it broadcasts, and whether it is open, is now a
question for the owner; the study itself never writes WiFi settings.

The owner answered within minutes: "I can see [the box's own] WiFi network. I'll see if I can turn off the WiFi
from the UI. Or maybe you can take a stab - see what you can do, and write it up." Then: the HS-BOX's stock UI has
a WLAN switch on its System page, and it is on. That differs from the SC-BOX, whose UI had no WiFi page at all.
Claude recommended the owner flip the stock switch, because it sends whatever request the firmware's own UI was
built to send, and the agent's version would be a guess. As a fallback it wrote a one-shot script (outside the
repo) that does what the SC-BOX taught: a write to the WiFi setting that carries only `enable: false`, keeps the
mode, sends no scan list and no secret (the backend copies every write body into its log), then reads the
setting back and checks the wired side still answers. The stock switch turned out to be greyed out in the on
position, even with the UI unlocked; the owner called that "weird and wrong" and said "try your hand". Draft
entry. Outcome: the box accepted the write. Read back twice, the setting showed WiFi disabled with the mode
unchanged, and the box still answered on its cable. So the API can do what the greyed-out switch will not. Whether
the network has really gone was the phone's call, and it said no: the network was still listed after the write,
also after reopening the phone's settings. The flag changed and the radio, it seems, did not.
A fresh scan still showed it, with no lock. The owner joined it from the phone, opened the box's own pages over it
and saw status and the hashrate chart, and reframed it: "it's a way for a mobile device to easily check the
miner's status independently of the LAN." Claude agreed that is what it does, and pushed back on what else it does.
An open network can be joined by anyone in radio range. Status pages need no password on this firmware anyway, but
a login over open radio sends the password encrypted with a key built into every unit (gbox's own code uses it), so anyone listening can
decrypt it or replay it. And reaching the box's own address from the radio side does not show whether the box also passes
traffic on to the rest of the wired network; that needs one more test from the phone.
The owner had the same test in mind at the same moment. From the phone on the box's network, two other miners on
the wired network did not load; both requests hung. So the box does not pass traffic on, at least to those two:
the exposure is the box itself. The finding went into the security notes and the firmware reference: an open
network on the newer HS-BOX that neither the stock UI nor the API write turns off, and the advice never to unlock
the UI over it.
A read-only pass over the box's own log, with the owner typing the password, settled the cause: the box logged the
write as "Wifi sta disable". The setting starts and stops the box joining someone else's network, as on the
SC-BOX, and never touches the network it broadcasts. Its list of nearby networks vanished from the read too, so
that list had come from the station side. One request to the box's control port, asking only whether control was allowed,
got "access denied" from the wired network, so the port gives reads only there; the radio side was not asked. One
question stayed open:
whether a restart changes anything.
The owner kept the station side off rather than undo the write: "I'd rather not have the HS try to join other
networks." The open network stays, used for viewing only, never for unlocking the UI.
At the close the owner asked for the findings as a page of their own, "an HS BOX WiFi Operation artifact", kept
with the study's files, and asked how the project had come to the SC-BOX's WiFi in early September. The page lays
the two together: the same setting and the same station-only behaviour on both, with the difference in the
hardware (an access point the firmware keeps on, no radio at all, and a radio that never showed one).
While the page was being written the SC-BOX's web side failed: 22 minutes of server errors, then refused
connections, while the plug read full power. The owner asked why the ladder waited until the 30-minute deadline
when the box "appears" to be hashing but "may not be doing useful work", and asked for that to be the next
session's first job. Two numbers already answer half of it. The miner's own average hashrate, read once from its
mining port during the silence, implies about full rate across the gap, so the chips were working; whether the
shares reached the pool was not read and is the open half. The wait itself is the design: full power reads as "the
path, not the miner", and only the deadline acts, counted from the first refusal, because a server error is still
an answer. The owner offered a network tap and an old laptop to watch the link; Claude suggested the node the
miners mine through already sees every share, which needs no tap.
The owner settled the open half from the node's own screens: the gateway kept handing work to all three miners
through the gap, total hashrate matched three boxes working, and the pool's graph for the owner's payout stayed
steady. "I think the box WAS hashing correctly and winning shares out the side window. Just didn't answer the front
door." Claude agreed, noting that handed-out work proves a live connection rather than accepted shares, and that a
pool graph is smoothed; a drop of nearly half the total would likely have shown. The finding turns the deadline
question around: in this state the cycle cost hashing and bought back only control.
The owner closed the smoothing caveat: the same graph has shown much shorter drops before, and a 56-minute loss of
nearly half the total "would have shown a big rectangular dip". It showed none.

## 2026-11-02 evening, session 21a6f691 (no letter): the web-dead episode read end to end

The owner's order from the previous session stood as this one's first job: reconstruct the SC-BOX's 19:08 to 20:04
episode and judge whether the box was doing useful work. Three things came out of gbox's own files and code, read
only, nothing sent to the miner.
The puzzling two and a half minutes between the 20:00 deadline and the 20:02:36 cycle were not a delay. The plug
call blocks through the whole 120-second off period and the event line is written when power comes back, so its
time is the "on" moment. The cut itself came at the first poll after the deadline, about 20:00:35. The cycle cost
about three minutes of hashing; the box was back at speed by 20:04 and ran cleanly after.
The bigger finding is that gbox had the answer in hand the whole time and threw it away. On this box each sample
reads the mining port (4028) first, then two web pages. Through all 105 failed polls of the silence the mining port
answered; the row failed at the next step, a web read, and the whole sample was discarded, mining-port figures
included. The 0.13.0 diagnostic only covers the opposite case, where the mining port fails and the web side is
probed. Checked against history: in the three earlier full-power freezes (10-06, 10-11, 10-18) every failed row
failed at the mining port itself. So the mining port separates the two states cleanly: frozen means it is silent;
"hashing but not answering the front door" means it answers.
Verdict, with the pool-side evidence the owner gathered last session: useful work, yes; the deadline cycle bought
back control, not hashrate. Per-worker share counts on the node were not read (not reachable from this PC).
The design question went to the owner as options, not a decision: log the mining-port figures when the web side
fails (evidence only, Claude's recommendation, for 0.14.0 gate 2), or also let the deadline wait while the
mining port shows shares advancing, or leave it.
The owner chose the first option for 0.14.0 gate 2 and queued a design session for the rest. Claude then found
that the cycle was, by the project's own rules, a defect: decision D2 says only a miner that did not answer at all
is silent, but the poller judges "answered" from the last read that failed, so a refused web page counted as
silence although the mining port had just answered in the same sample. Fixing that alone would let the box run
indefinitely with no web control, so it went to the design session rather than into gate 2. The record also
showed the state was not new: a session diagnosed it on 10-26 and wrote "consider falling back to 4028 when the
web backend errors"; the next release built the opposite case and the "consider" line never became a decision.
The owner asked how valuable data went unused for so long, for a rule that makes Claude surface it, and whether a
replacement controller board (about $80) would cut the hangs. A scan of the logs by failure kind went out to
answer the last question from evidence.
The scan came back with the right shape and the wrong counts: it found about half the power cycles the event log
holds. Claude rejected its numbers and recounted from the event lines themselves, which record the wall draw before
every cut. Of 89 cycles since 10-16, 82 were low-watt hangs: the draw fell to a few tens of watts and the miner
dropped off the network entirely, on both its web side and its mining port. The rate roughly doubled from 500 to
725 MHz. No full-power freeze has happened since 10-19. A hang where the controller leaves the network is the
controller going down; whether it fails on its own or is knocked over by the hashboard side, the logs cannot say,
and a board swap at a fixed clock and supply is the experiment that can. Lesson for delegation: a subagent's
counts are checked against one direct count before they carry a conclusion.
Correction, later the same evening. The scan's count was right and Claude's recount was wrong. The event log also
records each cycle a second time, quoted inside the miner's next "restarted after ..." line, and Claude's search
counted those quotes as cycles, doubling the total. Counted from the power events themselves: 47 cycles since
10-16, of which 43 were low-watt hangs, 3 supply drops and 1 the web-dead cycle. The mix and the reading stand; the
rate is about 2.3 low-watt hangs a day at 500 MHz and about 5 at 725, half the figures first written above. The
lesson inverts: a check that contradicts a subagent is itself a claim, and gets the same scrutiny.
The owner decided to buy the replacement board and set the shape of "done": a fleet controller for all three
miners that shows, alerts and acts, with no gaps between the miners and the node, few outside dependencies, and a
LAN-attached Zigbee gateway for the new plugs, with a design session for structure and looks later in the week.
The line-voltage comparison set as a next step on 10-21 was finally run: across 25 hangs, the supply showed no
sag before the draw collapsed, no different from ordinary moments, and no time-of-day pattern. The 30-second
samples cannot see a dip shorter than that.
The owner then settled the shape of the fleet work: a network-attached Zigbee coordinator so the load shedder and
gbox can live on separate machines, ntfy for alerts, and share-gap detection read from each miner's own mining
port, with the node's view as an optional add-on. On where gbox should run, Claude argued against the node box
itself: the watcher should not fail with what it watches, and installs there had already broken the gateway once.
The owner's memory reading withdrew Claude's other argument (memory was not tight), and the owner's power figures added a
new one: the spare desktop draws 45 W, over $100 a year. Research by a subagent found a supported Ethernet
coordinator, ruled out the oldest Raspberry Pi for the Zigbee software, and priced a small low-power PC that would
pay for itself against the desktop in under two years. An inventory confirmed gbox is single-miner throughout. Both
fed a pre-read for a design session the next day, which recommends running one proven watchdog per miner under a
thin fleet layer rather than rewriting the most-tested code to hold miner IDs.
Late in the evening the host question kept moving. The owner set the session for the next afternoon and, with cash
tight, chose machines on hand for three months: the spare desktop with a fresh install on its second disk. Claude
pointed out that a second disk isolates nothing, since root on the new system can mount the old one holding private
data, and recommended pulling that drive. On the system, Claude argued for an Ubuntu long-term release over Devuan
because every service involved documents that path. A one-line check on the desktop then showed its Core 2 lacks
two instructions some compiled Node.js add-ons need, which puts the Zigbee software at risk there; a web search
found no official requirement either way, so it became a ten-minute test for the session. The owner then offered
a newer laptop with a Core i5, which has both instructions and likely draws far less, and it went into the register
as the leading candidate.

### 2026-11-08, session 706b85d0: which plugs

The owner asked the agent to look in the gbox-related projects for the recommended smart plugs with energy
monitoring. The agent found a recommendation written for another project (Zigbee plugs) and presented it. It
closed with the caveat that gbox cannot drive Zigbee plugs, which should have come first. The owner then asked
for the best locally controlled, metered plug for gbox.

Reading `plug.py` and the plan settled the first question: gbox has one driver, for TP-Link's original protocol,
and Shelly and Tasmota drivers are planned but not built. So the ranking is by what gbox can drive, with the
current Kasa plug first, a Shelly plug second once a driver exists, and Zigbee and Matter plugs out of reach.
Web searches were thin: no Shelly API page, so the Shelly claims are labelled unverified.

The finding that mattered: a TP-Link support thread says a Tapo plug loses its time-related features, energy
monitoring included, after an outage with no internet. gbox's boot check reads the plug meter after a power
cycle, and the ISP drops with the grid. Whether the legacy-protocol plug behaves the same is unknown, so a
bench test with the router's WAN blocked was logged as a decision.

The owner asked that the table and vendor notes become a permanent artifact in the gbox project. Written as
`docs/plug-options.md` plus an HTML copy, and published as a private artifact. Four gbox decisions went into
the owner's register (GB-085, GB-086, GB-087, GB-089). Nothing in the code changed. On 2026-11-17 the agent
confirmed the doc had no newer edits (the file's last write was the session's own, nothing new on the remote,
the published artifact matched the local HTML), ran the pre-push leak check with a positive control, and pushed.

Also on 2026-11-17 the owner answered all four yes: build the Shelly driver after gate 2 and buy one Shelly
Plug US first (GB-085); run the no-internet meter test (GB-086); buy a spare legacy-firmware Kasa if one is
available (GB-087); check the Shelly listing for UL before buying (GB-089). A search found the HS110 listed as
End of Life on TP-Link's US site in a 2020 thread, so the spare and the test plug are open follow-ups (GB-260,
GB-258). The owner asked to keep the split between this project and unrelated home projects strict. A section
comparing two Zigbee dongles was moved out of this repo to the project it belongs to, and this entry was
reworded to match; the pushed history still holds the earlier text (GB-261).
Later on 2026-11-17 the owner decided to leave the public history as it is (GB-261): the follow-up commit removed the
section from the tree, and the earlier commit keeps only a dongle comparison that names no account, address or person.
Last answers of 2026-11-17: the owner chose (a) on both remaining plug rows. GB-260: the spare is a KP115 bought new, the
plug TP-Link named as the HS110's replacement, with its protocol read on arrival before any firmware update, because
whether it still speaks the legacy protocol gbox drives is unknown. GB-258: the no-internet meter test runs on that
plug the day it arrives, with the owner blocking the router's WAN and the agent reading the plug's state and meter
after a power cycle. Nothing is bought and nothing has been run, so the fear that the meter stops after an outage
stays unverified.
Update of 2026-11-17, evening: the owner changed GB-260. He found two HS110 plugs sold as new and ordered both, due on
2026-11-25, instead of buying the newer KP115, so the spare and the test plug are now the plug gbox already drives, with
its meter. Whether they arrive on the original protocol is unknown until they do; they are checked before any firmware
update. He also factory-reset the plug meant for the shared miner supply and will test it for on and off cycling. A reset
clears the plug's Wi-Fi setup, so its address has to be read again, and whether it also clears a schedule held in the
vendor's cloud is the open question behind the 06:30 shutdowns of September, so a read-only overnight watch is logged
as GB-269 for his answer.
Evening of 2026-11-17: the owner answered GB-269 with (a) and asked for a scan for the reset plug by its new label. The
scan found it on its old address under the name it was given after the reset, unchanged hardware address, relay on, no
meter, original protocol. A read-only watcher then started on the owner's word: it reads the plug every 15 seconds
until 07:00 the next morning and sends nothing but read commands, so the 06:30 question (does a reset clear a rule
held in the vendor's cloud) gets a recorded answer either way. Its first reads show no schedule, countdown or away-mode
rule on the plug and a cloud binding. The relay had switched on about four minutes earlier, probably from the owner's
own testing. The result is not yet read.
The owner's working hypothesis, stated the same evening: the 06:30 shutdowns came from a schedule stored on the plug
itself, now cleared by the reset, because the vendor app showed no schedule for weeks while the plug still switched
off every morning. The existing record cuts against the plain version: on 2026-09-28 read-only reads showed every
rule list on the plug empty and its next action as none up to 06:29:46, and the relay was off at 06:30:02. So a
rule on the plug would have to live somewhere those reads do not list, or the command came from outside it. Tonight's
watch cannot separate those two: a quiet 06:30 would fit either a cleared hidden rule or a cloud-side rule dropped by
the reset, and a repeat would show the rule lists empty again at the moment of the cut.

### 2026-11-17, session 706b85d0, end of session (11-08 and 11-17)

The session began as a simple look-up and ended as a small study of the plug layer. The owner's goal, from his first
words: look in the gbox projects "and find the recommended smart plugs with energy monitoring to buy." The agent's
first answer came from another project's research and recommended plugs gbox cannot drive; reading the plug code
turned the answer around. gbox has one plug driver, for the original TP-Link protocol, and the plan lists Shelly and
Tasmota as later drivers. The ranking that resulted: the plug already in use first, a Shelly plug second once a
driver exists, Zigbee and Matter plugs out of reach.

Decisions, all the owner's: build the Shelly driver after gate 2 and buy one Shelly plug first (GB-085); run a
no-internet meter test (GB-086); check the Shelly listing for the safety mark before buying (GB-089); leave the
public history as it is (GB-261); and, changing his own earlier answer, order two HS110 plugs sold as new instead of a
newer model, due 2026-11-25 (GB-087, GB-260), with the meter test to run on one of them before any firmware update
(GB-258). A search had shown the HS110 listed as end of life in the US, which prompted the question but not the
choice. Pushback ran both ways: the owner asked that an unrelated home project's content leave this repo, and the
agent withdrew it and logged the cost (the earlier commit stays in public history by decision). The agent's own
recommendation for a USB Zigbee dongle was set against an earlier decision for a LAN coordinator, which went to the
owner as a question rather than being resolved by the agent.

What was built: a plug options page in this repo and as a private artifact, and a read-only watcher on the plug meant
for the shared miner supply, started on the owner's word the evening of 2026-11-17. The owner's hypothesis is that the
September 06:30 shutdowns came from a schedule stored on the plug and cleared by the factory reset. The September
reads cut against the plain version (the plug's rule lists were empty until the second of the cut), so the watch is
written to record the window rather than to confirm anything. It runs three ways at once (the session's shell, a
detached process, a one-shot scheduled task at 06:10) because a child of the session may die when the session ends.
Verification so far: the plug was found by its new label on its old address, the first reads show no rules, and
the detached process wrote rows after its first launch failed on a quoting error. Not verified: that any writer
survives the session ending; the result of the night.

Left out or deferred: the Shelly driver (after gate 2), buying anything, the meter test (after the plugs arrive),
and the two process-level proposals from the retro (a drafting checklist and an identity check before writing into
a repo), which sit in the owner's register as proposals.

### 2026-11-19, session f03612ef: the second HS105 watch
Goal, in the owner's words: "check the gbox project for your idea to run a python script to check the relay status on
the HS105 smartplug. See if that python is running. If not, start it again; there is more RAM available now."
The idea was the read-only watch from the 11-17 session (GB-269 (gbox)). Found by searching the status file and the
register, not by memory. It was not running: the session-shell copy had been killed for low memory on 11-17, and the
detached copy had finished at its own end time, 06:59 on 11-18.
Finding nobody had read: 2,704 rows, relay on in every one, no schedule, countdown or anti-theft rules, no read
errors, no gaps, no on-time reset. The plug did not switch off at 06:30 after the factory reset. That fits the owner's
hypothesis that the September shutdowns came from a rule stored on the plug, but it is one night, so it stays a lead.
Decision: GB-270 (gbox), put as (a) restart detached through 2026-11-20 07:00, (b) several nights, (c) no restart.
Recommendation (a), because the detached copy survived the earlier memory kill and a second night makes one clean
night less likely to be luck. The owner answered "GB-270 a". Started 11:29, first rows clean.
Built: a small read-only summary script that prints the verdict and the rows around 06:30, so the next read is one
command. Checked against the finished first watch (it reports clean, as read by hand).
Process note: the session tripped the same Stop hooks five times (file names as plain text, an ID without its project)
and fixed each silently; the owner asked why it was not raised. The proposal already sat in the register as ALL-270
(All projects); he approved it ("It's a good idea") and it became a feedback memory with a pre-send checklist.
Not verified: that the new watch survives to 07:00; whether September's cause was a rule the reset cleared.
Left out: any switch command to the plug; putting the plug into the live power config (decision of 10-31 stands).

## 2026-12-16, session 93f00373 (PC, Sonnet 5.5): a cold HS-BOX, found and read

Goal, in the owner's words: "open the gbox claude project", then "one of the HS Boxes is cold and has a red light.
Look into that and find what's wrong."
Reading AGENTS.md and STATUS.md first gave the state of the HS110 swap: not started, and the owner confirmed the new
HS110 was not yet in the supply's mains path. Probing both HS-BOXes read-only (ping, HTTP, port 4028) found HS-BOX #1
off the network entirely (no ARP entry, no open port) while HS-BOX #2 on the same shared supply was healthy, so the
shared supply was not the cause. The owner then reported steady red on the main LED, a slow 1 s red blink on the button
LED, slow fans, and a dark Ethernet jack.
Proposals and decisions: the agent proposed a cable and port swap, then a single-box DC-lead pull, never the plug that
feeds both boxes (the 10-31 decision stands: no automatic power cuts on the HS-BOXes). The owner instead cut the whole
supply by hand and put the new HS110 inline as a dumb switch with no address yet. Both boxes rebooted and #1 came back
hashing, which cleared the symptom but left the cause open.
Findings that changed the picture: (1) the MAC at #1's address matched the recorded one, so the identity is unchanged;
(2) after the reboot #1 showed 3.75% hardware errors at 8 minutes, falling to 2.0% by 15 minutes with no new errors
after the first 70, against 0.16% on the warm #2: a cold-start cost on the same weak chips as 11-02 (chip 16 first), not
a new fault; (3) the miner log of #1 shows the miner process stopped on 12-15 (about 45 hours of silence) while the
web layer and fans kept running: the miner API refused connections 25,285 times, the box sat at 19 to 20 C with fans
at 20%. Nothing abnormal precedes the stop in the retained logs, and the fan log starts after it. Why the Ethernet
link was dark is not explained by any log read.
Built: a detached read-only poller for both boxes (ping, HTTP, then 4028 elapsed time, hardware errors and hashrate
every 30 s), kept outside the repository. A read-only probe of #1 captured its chip table and three logs; the same probe
on #2 captured only its unauthenticated reads the first time because its login failed, and a retry was under way when
the session was saved.
Process: the log scan ran in a bounded subagent returning conclusions only. Choices were logged as register rows and
answered by number (the poll, the probe, the scan, the poller's extra column); the agent did not use the password in the
SC-BOX's config for the other box and had the owner run the probe himself.
Not verified: whether the miner stopped 12-15 about 02:00 local (the device clock is inferred as UTC+8); the meaning
of 3,386 "[cmos] next operation 3" lines absent from the 11-02 baseline; the cause of the hang; the cause of the
dark link; #2's logs.
Left out: any power command; configuring the HS110 (address change is the owner's next step); an alert for a dead miner
process (open as a register row).
Addendum, same session: the retry on the second HS-BOX succeeded (the first login had failed for an unknown reason, a
typo or the firmware's known intermittent failure). Its scan is the healthy-unit comparison: no gap over about a minute,
one restart (the owner's cut), connection-refused lines only at boot (82 against 25,285 on the stopped unit), no thermal
or voltage lines, hardware errors steady at 16 to 38 an hour. The "[cmos] next operation 3" line, flagged above as new
and unexplained, appears every 3 s on the healthy unit, so it is a normal heartbeat, not a fault sign. The one
discriminating signature of the stopped unit is the refused-connection storm from the miner API.
Second addendum, same session: the owner answered "480 a" to the dead-miner alert. Built a read-only watcher over the
poll CSV (kinds: off the LAN, miner process dead while the box still pings, uptime not advancing, hashrate zero, and
an information line for a restart; three consecutive polls to raise, once on start and once on clear) with 21 tests.
Design choices: it reads a file and sends nothing to any miner and never touches power, so the 10-31 rule that nothing
cuts power to the HS-BOXes automatically cannot be broken by it, and a test reads its own source to enforce that;
alerts land in a log and a local toast. Phone alerts were left out on purpose: the plan said ntfy, but no server
exists and a public topic would publish the alert text, so that is a new open question rather than a silent default.
Verified: tests pass; on a copy of the real log it raised nothing. Not verified: the toast, and an alert end to end on a
live fault.

## 2026-12-17, session 93f00373 (continued): the security pass on the alert watcher, and the fixes

Goal, in the owner's words: "run the security pass on hs_alert", then "484 a" (fix the findings, one branch and PR).
A fresh read-only reviewer, not the author, was given a written threat model and told not to edit. It found no command
injection (alert text reaches the toast only through an environment variable) and no route to the network or power
control, but three gaps that defeated the tool's purpose: any bad input ended the unattended loop silently; a byte-order
mark or a changed header made it read nothing and say nothing; and nothing alerted when the poller or the watcher went
quiet, the same "unnoticed for a day" failure it exists to catch. It also found log-line forgery through a newline in a
box name, a NUL that crashed the toast before the state was saved, a full history replay after any state loss, string
timestamp comparison, a partial last line read as data, path arguments that could overwrite the poll file, and nan or inf
readings that were not treated as a dead miner. Side effect to record: the reviewer started one real, benign toast on the
owner's PC while probing, despite a brief that said to avoid launching real toasts with hostile text.
Decision: the owner chose to fix all findings in one branch with a test per finding (the other options were only the
three high ones, or leaving it). Alternative considered and not taken: patching the old module in place. The module was
rewritten around positional columns, a tail read, a validated state file and a guarded loop instead, because most
findings shared one cause: it trusted its input.
Built: every loop pass is guarded and errors are logged once; the file is read from its tail as positional columns,
tolerant of a byte-order mark and bad bytes; a state file of the wrong shape is replaced; a new box is seeded from the end
of the file so nothing is replayed; timestamps are parsed, junk and future ones dropped; everything written or shown has
control characters stripped and length capped; the toast catches every error, uses the full path to PowerShell, and is
capped per run; a silent poller or box raises its own alert and a state heartbeat is written; paths that are the poll
file, each other, or a symbolic link are refused. 47 tests (the old 21 rewritten, a test per finding).
Verified: the new tests pass; a dry run on a copy of the real poll log raised nothing; the live watcher was swapped to
the fixed code and wrote a state file in the new shape.
Not verified: the symbolic-link refusal (that test skips on an account without the right to make links); an alert end to
end on a live fault; the toast on a real desktop. Left out and stated in the module: the one-hour blind spot after a
daylight-saving fall-back, restarts older than the last day while the watcher was down, and the watcher alerting about
its own death (it writes a heartbeat for something else to read).

## 2026-12-18, session 93f00373 (continued): the new plug, a stray address, and a decision already on record

Goal, in the owner's words: "update the HW details: the HS105 has been reassigned a new address and name ... The new
HS110 for the PSU supplying the 2 HS BOXES has its address now ... Check that you can read it." (The address is
left out of this log on purpose.)
The new meter plug was read-only checked (relay on, 292 W, the same figure as the owner's own watt meter, expected MAC at
the expected address) and the hardware file and its page were updated. The same scan showed a third plug at an address
that used to belong to the SC-BOX; the owner said it is another household plug, and a search of the live config, hooks,
settings, scheduled tasks and the Startup folder found nothing that still points at it, so nothing was removed. The old
standalone SC-BOX tool that hard-codes it is disabled and not running.
Finding that changed the plan: the search showed the public repo's tests still carry the owner's real subnet. The agent
proposed swapping the fixtures and, on its own reasoning, called the subnet weak evidence and leaned toward leaving the
history. That contradicted a decision the owner made on 2026-11-07 (full scrub including history, "defense in depth")
and a memory note recording it; the agent had not consulted either. The owner answered "486 a" to the narrow proposal;
the agent held the build because the decision on record is larger, the leak-check half would block every push until the
history is rewritten, and the prepared brief wants a replacement map shown first. The owner then chose a read-only
inventory (gate 1) as the next step. It is running in a read-only subagent; no repository edit has been made for it.
Not verified: the inventory result; the router reservation (an owner report, the agent cannot open the router page).
Left out: any fixture change, any rule change in the leak check, any history rewrite (all waiting for the map).
