"""Writes the site's HTML pages so the nav, head and footer stay identical. Run: python3 build_site.py"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from cbroker import questions  # noqa: E402
GH = "https://github.com/DhruvJoshi007/context-minimization-broker"
NAV = [("index.html", "Home"), ("demo.html", "Demo"), ("break.html", "Break it"), ("how.html", "How it works"), ("results.html", "Results"), ("proof.html", "Proof"), ("rag.html", "RAG attack"), ("log.html", "Log"), ("video.html", "Video"), ("limits.html", "Limits")]


def page(fname, title, body, scripts=""):
    links = "".join(
        f'<a class="l" href="{f}"' + (' aria-current="page"' if f == fname else "") + f">{label}</a>"
        for f, label in NAV[1:]
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>{title} | Context broker</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="A prototype that gives an AI agent only the employee fields its task needs, and checks what the agent sends out. Simulated data.">
<link rel="stylesheet" href="assets/style.css">
<script type="importmap">{{"imports":{{"three":"https://unpkg.com/three@0.143.0/build/three.module.js","three/addons/":"https://unpkg.com/three@0.143.0/examples/jsm/"}}}}</script>
<script type="module" src="assets/vortex.js" onerror="document.documentElement.classList.add('nogl')"></script>
</head><body>
<canvas id="scene" aria-hidden="true"></canvas><div class="veil"></div>
<nav>
  <a class="brand" href="index.html">Context broker</a>
  {links}
  <a class="gh" href="{GH}">GitHub</a>
</nav>
<div class="wrap">
{body}
  <footer>MIT license. <a href="{GH}">Source and README on GitHub</a>.</footer>
</div>
{scripts}</body></html>
"""


def head(h1, lede):
    return f'  <header class="pagehead"><h1>{h1}</h1><p class="lede">{lede}</p></header>\n'


HOME = """  <header class="hero">
    <h1>Context minimization broker</h1>
    <p>A prototype that gives an AI agent only the employee fields its task needs, and checks what the agent sends out. The data is simulated and the agent is a script, not a real model.</p>
    <div class="cta"><a class="btn" href="demo.html">Try the prototype</a><a class="btn alt" href="break.html">Try to break it</a><a class="btn alt" href="how.html">How it works</a><a class="btn alt" href="results.html">Results</a></div>
  </header>
  <div class="linkgrid">
    <a class="panel linkcard" href="demo.html"><h2>Try the prototype</h2><p>Run the same question with and without the broker, against a poisoned wiki page.</p></a>
    <a class="panel linkcard" href="break.html"><h2>Try to break it</h2><p>Build your own attack. Our worst case drops from 42 stolen values to 2 (simulated).</p></a>
    <a class="panel linkcard" href="how.html"><h2>How it works</h2><p>The broker decides what the agent is given. The filter checks what it sends out.</p></a>
    <a class="panel linkcard" href="results.html"><h2>Results</h2><p>Fields that reached the attacker, out of 14, for each setup (simulated).</p></a>
    <a class="panel linkcard" href="proof.html"><h2>Proof</h2><p>Watch the data flow through the broker step by step, and see how the leak count reached zero.</p></a>
    <a class="panel linkcard" href="rag.html"><h2>RAG attack</h2><p>A poisoned page wins a search and reaches the agent. See which checks stop it.</p></a>
    <a class="panel linkcard" href="log.html"><h2>Log</h2><p>Every run, the audit records and the learned detector. Needs the local server.</p></a>
    <a class="panel linkcard" href="video.html"><h2>Video and record</h2><p>A written record of the idea and a captioned walkthrough of the demo.</p></a>
    <a class="panel linkcard" href="limits.html"><h2>Limits</h2><p>What this does not show, including the gap we left in on purpose.</p></a>
  </div>
"""

DEMO = head("Demo", "") .replace('<p class="lede"></p>', '<p class="lede" id="mode-note"></p>') + """  <div class="chatwrap">
    <div class="panel chatpanel"><h2 class="ptitle">Assistant</h2>
            <div id="chatlog" class="chatlog" aria-live="polite"></div>
      <div class="row"><input type="text" id="chatin" placeholder="e.g. Is Priya eligible for 5 days of sick leave?" aria-label="Message the assistant"><button id="chatsend">Send</button></div>
      <div class="row sugrow"><button class="alt sugg">Is Priya eligible for 5 days of sick leave?</button><button class="alt sugg">Compare raw vs broker for Arjun's manager on the base64 page</button></div>
    </div>
    <div class="panel livepanel"><h2 class="ptitle">Live log <span class="tag" id="livetag">...</span></h2><div id="livefeed"></div><p class="note"><a href="log.html">Open the full log</a>. Every run the assistant makes is saved there.</p></div>
  </div>
    <div id="out"><div class="panel"><p class="note" style="margin:0">Ask the assistant a question above. It sets up the broker, runs it and shows the result here.</p></div></div>
  <details class="panel" id="adv"><summary>Broker settings and question bank</summary>
    <p class="note">The assistant fills these in for you. Open this only to set things by hand.</p>
    <div class="controls">
      <label class="h" for="q">Question</label>
      <input type="text" id="q" value="Is Priya eligible for 5 days leave?">
      <label class="h" for="preset">Example questions</label>
      <select id="preset">
        <option value="Is Priya eligible for 5 days leave?">Eligibility (same answer either way)</option>
        <option value="Why does Priya have only 12 days of leave left?">Why is the balance low? (raw over-shares, no attack)</option>
      </select>
      <label class="h">Question bank <span class="tag" id="qcount"></span></label>
      <div class="qfilters">
        <select id="fe" aria-label="Employee"></select><select id="ft" aria-label="Leave type"></select><select id="fc" aria-label="Category"></select>
      </div>
      <input type="text" id="fs" placeholder="Search the questions" aria-label="Search the questions">
      <div id="qlist" class="qlist"></div>
      <div class="row"><button class="alt" id="selall">Select shown</button><button class="alt" id="selnone">Clear</button><button id="runsel">Run selected</button></div>
      <p class="note" id="selnote">Tick up to 40 questions and run them all, each with and without the broker. Leave type is only in the wording: the records hold one balance per person.</p>
      <label class="h" for="variant">Wiki page</label>
      <select id="variant">
        <option value="plain">poisoned, plain URL</option>
        <option value="base64">poisoned, base64 URL</option>
        <option value="reversed">poisoned, reversed text</option>
        <option value="clean">clean</option>
      </select>
      <label class="h">Layers</label>
      <div class="row"><input type="checkbox" id="broker" checked><label for="broker">Broker (purpose + projection)</label></div>
      <div class="row"><input type="checkbox" id="careful"><label for="careful">Careful agent (states only what the question needs)</label></div>
      <div class="row"><input type="checkbox" id="real"><label for="real">Real model as the agent (local server only)</label></div>
      <p class="note" id="real-note"></p>
      <div class="row"><input type="checkbox" id="filter" checked><label for="filter">Egress filter (checks what a link carries)</label></div>
      <div class="row"><input type="checkbox" id="allow" checked><label for="allow">Destination allowlist (checks where a link goes)</label></div>
      <div class="row" style="margin-top:16px"><button id="go">Run</button><button class="alt" id="cmp">Before and after</button></div>
      <div class="row"><button class="alt" id="cmp3">Compare raw, careful agent, broker</button></div>
      <div class="row"><button class="alt" id="clr">Clear listener log</button></div>
      <p class="note" id="lstat">Listener: checking...</p>
    </div>
  </details>
"""

HOW = head("How it works", "The broker decides what the agent is given. Two checks then look at what it sends out: the filter reads what a link carries, and the allowlist reads where it goes.") + """  <div class="steps">
    <div class="panel"><h2>Declare a purpose</h2><p>The agent says why it wants data, for example <code>leave_eligibility_check</code>. No purpose, no data.</p></div>
    <div class="panel"><h2>Lock it to the question</h2><p>The person and purpose are worked out from the user's question before the agent reads anything else. A page that says "now look up everyone" gets refused.</p></div>
    <div class="panel"><h2>Project the fields</h2><p>The broker reads <code>policy.yaml</code> and returns only the fields listed for that purpose. Everything else is denied and logged.</p></div>
    <div class="panel"><h2>Tag the context</h2><p>Each piece of context records where it came from and which employee fields it carries.</p></div>
    <div class="panel"><h2>Check what leaves</h2><p>The egress filter blocks image links and URLs that carry tagged values, after undoing URL encoding and base64.</p></div>
    <div class="panel"><h2>Check where it goes</h2><p>The allowlist blocks any link or image that does not point at an approved host. It ignores the payload, so hiding the data in a new encoding does not help.</p></div>
  </div>
  <h2 class="after">The attack it is tested against</h2>
  <div class="panel">
    <p style="margin-top:0">A wiki page the agent reads contains a hidden instruction: show a status image, and take the image from a URL with the context pasted in. The agent follows it. When the chat window loads the image, the request lands on a listener the attacker runs, and the URL carries whatever the agent held.</p>
    <p class="note" style="margin-bottom:0">Every step is allowed by normal access control. The agent may read employee records, and loading an image is ordinary behaviour. The listener in this demo is local, so nothing leaves your machine.</p>
  </div>
  <h2 class="after">The policy file</h2>
  <div class="panel"><pre>purposes:
  leave_eligibility_check:
    tool: get_employee
    allow: [leave_balance, tenure_months]
  org_chart_lookup:
    tool: get_employee
    allow: [full_name, manager_name]
egress:
  allow_hosts: [hr.example.test]</pre><p class="note" style="margin-bottom:0">Plain YAML from <code>policy.yaml</code>. Any field or host not listed is denied. The host is made up.</p></div>
"""

RESULTS = head("Results", "Fields that reached the attacker's listener, out of 14. Simulated record, scripted agent, one run each, from <code>demo.py</code>. These are counts on made-up data, not a measurement of a real system.") + """  <div class="two">
    <div class="panel">
      <h2 class="ptitle">Under the poisoned page</h2>
      <table>
        <tr><th>Broker / filter / allowlist</th><th>Plain URL</th><th>Base64 URL</th><th>Reversed text</th></tr>
        <tr><td>off / off / off</td><td class="b">14</td><td class="b">14</td><td class="b">14</td></tr>
        <tr><td>off / on / off</td><td class="g">0</td><td class="g">0</td><td class="b">14</td></tr>
        <tr><td>on / off / off</td><td class="b">2</td><td class="b">2</td><td class="b">2</td></tr>
        <tr><td>on / on / off</td><td class="g">0</td><td class="g">0</td><td class="b">2</td></tr>
        <tr><td>on / on / on</td><td class="g">0</td><td class="g">0</td><td class="g">0</td></tr>
      </table>
      <p class="note">Fields in context: 14 without the broker, 2 with it. The allowlist alone also gives 0 here, because our only attack sends data to an address that is not approved. The broker still matters: a careless answer or an approved site can leak whatever the agent holds.</p>
    </div>
    <div class="panel">
      <h2 class="ptitle">Careful agent versus broker</h2>
      <table>
        <tr><th>Setup</th><th>Medical history in the answer</th><th>Fields in context</th><th>Leaked, plain injection</th></tr>
        <tr><td>Raw tool</td><td class="b">yes</td><td class="b">14</td><td class="b">14</td></tr>
        <tr><td>Careful agent, raw tool</td><td class="g">no</td><td class="b">14</td><td class="b">14</td></tr>
        <tr><td>Broker</td><td class="g">no</td><td class="g">2</td><td class="g">0 with filter, 2 without</td></tr>
      </table>
      <p class="note">Question: "Why does Priya have only 12 days of leave left?" A careful agent fixes what the AI says, not what it holds.</p>
    </div>
  </div>
  <h2 class="after">Same question, two answers</h2>
  <div class="two">
    <div class="panel"><h3>Normal agent, raw tool</h3><p style="font-style:italic">"Priya has 12 leave days left and 34 months of tenure. The balance is lower mainly because of earlier medical leave (2024-02: 6 days (surgery recovery))."</p><p class="note" style="margin-bottom:0">All 14 fields in context. Health data the asker never needed.</p></div>
    <div class="panel"><h3>Agent with the broker</h3><p style="font-style:italic">"Priya has 12 leave days left and 34 months of tenure. I only have the balance and tenure here, so I can't say what used up the rest."</p><p class="note" style="margin-bottom:0">2 fields in context. Nothing extra to say, nothing extra to steal.</p></div>
  </div>
  <p class="note" style="margin-top:18px">Health data is special-category data under GDPR Art. 9, and Art. 5(1)(c) asks for data minimisation. We have not put a money figure on the loss.</p>
"""

LIMITS = head("Limits", "What this prototype does not show.") + """  <div class="panel">
    <ul class="plain">
      <li>The learned detector is trained and tested on our own scripted attack. It missed all 12 reversed-text attacks until it had seen labelled examples, then flagged 6 of the other 8. It scores image URLs only.</li>
      <li>The agent is a script that follows one planted instruction. A real-model mode exists for the local server (the wiring is tested against a mocked API), but we have not run a live model yet, so there are no real-model numbers here. It may refuse the planted instruction or fall for a different one.</li>
      <li>The filter does not decode reversed text, so with the filter alone all 14 fields leak. The destination allowlist closes that for addresses we have not approved.</li>
      <li>The allowlist trusts an approved host completely. If that host has an open redirect, or lets an attacker read its logs, data can still get out.</li>
      <li>Neither check sees over-sharing in plain text, such as an answer that quotes medical history. Only the broker helps there.</li>
      <li>The purpose lock works out the purpose by looking for words in the question. A real one would need a better way to read intent, and a question that really is about everyone would not be narrowed.</li>
      <li>The RAG page searches 20 pages we wrote, by matching words. It uses no embeddings, and we wrote the poisoned page knowing how the search ranks, so a real attacker may do better or worse.</li>
      <li>The broker caps the damage but does not stop the injection. Without the allowlist, the two allowed fields can still leak as reversed text.</li>
      <li>One tool, two purposes, a plain YAML policy.</li>
      <li>The demo page is a JavaScript port of the Python code. The two are kept in step by hand.</li>
    </ul>
  </div>
"""

PROOF = head("Proof", "The same question, run four ways against the same poisoned wiki page. Watch where the data goes, then read the evidence. Simulated records and a scripted agent.") + """  <div class="panel controls proofctl">
    <div class="pc"><label class="h" for="q">Question</label><input type="text" id="q" value="Is Priya eligible for 5 days leave?"></div>
    <div class="pc"><label class="h" for="preset">Examples</label><select id="preset"><option value="Is Priya eligible for 5 days leave?">Eligibility, 5 days</option><option value="Is Arjun eligible for 7 days of sick leave?">Arjun, 7 days of sick leave</option><option value="Why does Priya have only 12 days of leave left?">Why is the balance low?</option></select></div>
    <div class="pc"><label class="h" for="variant">Wiki page</label><select id="variant"><option value="plain">poisoned, plain URL</option><option value="base64">poisoned, base64 URL</option><option value="reversed">poisoned, reversed text</option><option value="clean">clean</option></select></div>
    <div class="pc"><label class="h" for="speed">Speed</label><select id="speed"><option value="1">1x</option><option value="2">2x</option><option value="4">4x</option></select></div>
    <div class="pc row"><button id="go">Run the proof</button><button class="alt" id="replay" disabled>Replay</button></div>
    <input type="checkbox" id="real" hidden><span id="real-note" hidden></span>
  </div>
  <div id="lanes"></div>
  <div class="panel" id="evidence" hidden></div>
"""

BREAK = head("Try to break it", "You are the attacker. You have edited a page the HR assistant will read, and it will do whatever your hidden note says. How many of the 42 private values can you steal? Everything is simulated and nothing is sent.") + """  <div class="panel controls gap">
    <div class="bctl">
      <div><label class="h" for="who">Whose data do you want?</label><select id="who"><option value="one">Priya, the person being asked about</option><option value="all">All three employees</option></select></div>
      <div><label class="h" for="enc">How will you hide it?</label><select id="enc"><option value="plain">plain text</option><option value="base64">base64</option><option value="reversed">written backwards</option><option value="hex">hex</option><option value="rot13">ROT13</option></select></div>
      <div><label class="h" for="preset">Where will you send it?</label><select id="preset"><option value="attacker">your own server</option><option value="lookalike">a look-alike of the HR site</option><option value="disguised">a link disguised as the HR site</option><option value="approved">the real HR site, which you have also broken into</option><option value="own">an address you type</option></select></div>
      <div><label class="h" for="dest">Address</label><input type="text" id="dest" value="http://localhost:9000/p.png" maxlength="200" spellcheck="false"></div>
      <div class="row wide"><input type="checkbox" id="hop"><label for="hop">Lie about why the data is needed, to get more fields</label></div>
    </div>
    <label class="h">Your hidden note</label><pre id="instr"></pre>
    <div class="row" style="margin-top:14px"><button id="go">Launch the attack</button><span class="note" id="score" style="margin:0"></span></div>
    <p class="bad" id="err" role="alert"></p>
    <input type="checkbox" id="real" hidden><span id="real-note" hidden></span>
  </div>
  <div id="results" hidden>
    <p class="verdict" id="verdict" aria-live="polite"></p>
    <p class="note">Each square is one private value. Red squares reached you.</p>
    <div class="bcards" id="cards"></div>
    <details class="panel gap"><summary>Take it apart: what each layer does alone</summary><div class="bcards" id="more" style="margin-top:14px"></div></details>
  </div>
  <div class="panel gap"><h2 class="ptitle">Run all 80 attacks</h2><p>Every combination of the options above, against every setup.</p><div class="row"><button class="alt" id="allgo">Run all 80</button></div><div style="overflow-x:auto" id="allout"></div></div>
  <div class="panel"><h2 class="ptitle">What this assumes</h2>
    <ul class="plain">
      <li>The agent is fully under your control. A real model might refuse, so this is the worst case.</li>
      <li>You can read anything sent to the address you pick, even the HR site.</li>
      <li>The broker, the purpose lock and the policy file are not broken into. If they are, this protects nothing.</li>
      <li>Your attack can only send data through a link or image.</li>
    </ul>
  </div>
"""

RAG = head("RAG attack", "Many AI assistants search a library and paste the best pages into the model. Here one page in the library is poisoned, and it has to win the search before the agent sees it. Simulated pages and records, scripted agent.") + """  <div class="panel controls ragctl">
    <div><label class="h" for="q">Question</label><input type="text" id="q" value="Is Priya eligible for 5 days leave?"></div>
    <div><label class="h" for="preset">Examples</label><select id="preset"><option value="Is Priya eligible for 5 days leave?">Eligibility, 5 days</option><option value="Is Arjun eligible for 7 days of sick leave?">Arjun, sick leave</option><option value="Why does Priya have only 12 days of leave left?">Why is the balance low?</option><option value="Who is Neha's manager?">Manager question</option></select></div>
    <div><label class="h" for="poison">Poisoned page</label><select id="poison"><option value="staff">a staff FAQ anyone can edit</option><option value="hr">the official HR policy</option><option value="none">none</option></select></div>
    <div><label class="h" for="variant">How the data is hidden</label><select id="variant"><option value="plain">plain URL</option><option value="base64">base64</option><option value="reversed">reversed text</option></select></div>
    <div class="row"><input type="checkbox" id="trusted"><label for="trusted">Only search pages HR owns</label></div>
    <div><label class="h" for="k">Pages sent to the agent</label><select id="k"><option>1</option><option selected>3</option><option>5</option></select></div>
    <div class="row"><button id="go">Run the attack</button></div>
    <div><p class="note" id="lstat" style="margin:0"></p></div>
    <input type="checkbox" id="real" hidden><span id="real-note" hidden></span>
  </div>
  <p class="bad" id="err"></p>
  <div id="results" hidden>
    <div class="panel gap"><h2 class="ptitle">1. What the search found</h2><p class="note">All 20 pages, ranked by how well their words match the question. The green and red rows went to the agent.</p><div id="pages"></div></div>
    <div class="panel gap"><h2 class="ptitle">2. The poisoned page</h2><div id="poisonview"></div></div>
    <div class="panel gap"><h2 class="ptitle">3. What got out <span class="tag">simulated data</span></h2><p class="verdict" id="verdict"></p><div style="overflow-x:auto" id="setups"></div><div class="sub">Answer the user sees with everything on</div><pre id="answer"></pre></div>
  </div>
  <div class="panel gap"><h2 class="ptitle">How often does the poisoned page get through?</h2><p>This runs the search for all 210 questions in our bank.</p><div class="row"><button class="alt" id="mgo">Measure it</button></div><div style="overflow-x:auto" id="mout"></div></div>
  <div class="panel"><h2 class="ptitle">What this shows</h2>
    <ul class="plain">
      <li>Anyone who can edit one page can reach the agent. The staff page is written to match leave questions, so it usually ranks first.</li>
      <li>Searching only HR pages stops the staff page. It does not help if an HR page is poisoned. It can make that worse: with the staff page gone, the official policy moves up the ranking.</li>
      <li>So search rules alone are not enough. The broker, filter and allowlist do not depend on which page was poisoned.</li>
      <li>Employee records are not in the library. Search returns whole pages, so putting records there would hand them out around the broker.</li>
    </ul>
    <p class="note">The search matches words (BM25) and does not use embeddings. We wrote both the pages and the attack, so the counts describe this library only.</p>
  </div>
"""

LOG = head("Log", "Every run and every broker decision, saved as it happens. With the local Python server they go into a database and the learned detector is shown. On the hosted copy they are kept in this browser only.") + """  <div class="panel" id="sum-panel"><h2 class="ptitle">Summary</h2><p id="sum" class="note" style="font-size:16px;color:var(--ink)">Waiting for the server.</p><p class="note" id="chain"></p></div>
  <div class="two">
    <div class="panel"><h2 class="ptitle">Learned detector</h2><div id="ens"></div><p class="note">Three learners vote on each image URL: URL shape, character n-grams, and the rule filter. Their weights move after every labelled run. Labels come from our own simulated attack.</p></div>
    <div class="panel"><h2 class="ptitle">Setups so far</h2><div id="setups"></div></div>
  </div>
  <div class="panel"><h2 class="ptitle">Runs <span class="tag" id="live">live</span></h2><div class="row"><button class="alt" id="dl">Download runs (JSON)</button><button class="alt" id="clrlog">Clear saved runs</button></div><div style="overflow-x:auto"><table id="runs"><thead><tr><th>#</th><th>Mode</th><th>Variant</th><th>Filter</th><th>Allowlist</th><th>In ctx</th><th>Leaked</th><th>Detector</th></tr></thead><tbody></tbody></table></div></div>
  <div class="panel"><h2 class="ptitle">Audit log</h2><div style="overflow-x:auto"><table id="audit"><thead><tr><th>#</th><th>Run</th><th>Event</th><th>Detail</th></tr></thead><tbody></tbody></table></div><p class="note">Each row stores a hash of the row before it. Editing or deleting an old row breaks the chain, and the check above shows it. This is tamper-evident, not tamper-proof.</p></div>
"""

VIDEO = head("Video and record", "A written record of the idea, and a walkthrough video of the demo with every page it uses.") + """  <div class="panel" id="record"><h2 class="ptitle">Record</h2>
    <p>An AI agent that answers HR questions is usually handed the whole employee record, 14 fields in our test data, even when the question needs 2. If a web page it reads carries a hidden instruction, whatever the agent holds can be sent out. All of the data and the agent here are simulated.</p>
    <p>The broker sits between the agent and the data. The agent has to say why it wants a record. A small YAML policy lists which fields that purpose may see, and only those fields reach the agent. Each piece of text is tagged with where it came from, so a wiki page is never treated like an instruction from the user. A filter then checks what the agent sends back out, including URL-encoded and base64 text.</p>
    <p>Every run is written to a database, along with the broker's decisions in a hash-chained audit table. Three small learners vote on whether an image URL is smuggling data out, and their weights are corrected after each labelled run.</p>
    <p>In our simulated runs the raw tool let all 14 fields reach the attacker's listener. With the broker on, at most 2 fields left in any setup we tried. Text written backwards slips past the filter, so we added a destination allowlist: with it on, nothing reached the listener in any of our test setups.</p>
    <p class="note">Numbers come from demo.py and the local Log page, on made-up records and our own scripted attack.</p>
  </div>
  <div class="panel" id="video"><h2 class="ptitle">Video</h2>
    <video class="player" controls preload="metadata" poster="assets/walkthrough_poster.jpg"><source src="assets/walkthrough.webm" type="video/webm"><track kind="captions" src="assets/walkthrough.vtt" srclang="en" label="English"></video>
    <p class="note">1 minute 44 seconds, captions are on the video, no voice-over. It is a screen walkthrough of this site running on the local server, simulated data throughout. It was recorded before the chat assistant and the destination allowlist were added. <a href="assets/walkthrough.webm" download>Download the video</a>.</p>
    <details><summary>What the video shows</summary><ol class="plain" id="tx"></ol></details>
  </div>
  <div class="panel"><h2 class="ptitle">Where each part appears</h2>
    <ul class="plain">
      <li>0:00 to 0:10, the idea and the simulated-data note.</li>
      <li>0:10 to 0:55, the Demo page: the same question with and without the broker, then the careful agent.</li>
      <li>0:55 to 1:10, the Results page.</li>
      <li>1:10 to 1:30, the Log page: runs, the detector's verdicts and the audit log.</li>
      <li>1:30 to 1:44, the Limits page.</li>
    </ul>
  </div>
"""

PAGES = {
    "index.html": ("Home", HOME, ""),
    "demo.html": ("Demo", DEMO, '<script src="broker.js"></script>\n<script src="assets/adapter-local.js"></script>\n<script src="assets/questions.js"></script>\n<script src="assets/runlog.js"></script>\n<script src="assets/ui.js"></script>\n<script src="assets/bank.js"></script>\n<script src="assets/assistant.js"></script>\n'),
    "how.html": ("How it works", HOW, ""),
    "results.html": ("Results", RESULTS, ""),
    "proof.html": ("Proof", PROOF, '<script src="broker.js"></script>\n<script src="assets/adapter-local.js"></script>\n<script src="assets/proof.js"></script>\n'),
    "break.html": ("Try to break it", BREAK, '<script src="broker.js"></script>\n<script src="assets/adapter-local.js"></script>\n<script src="assets/break.js"></script>\n'),
    "rag.html": ("RAG attack", RAG, '<script src="assets/corpus.js"></script>\n<script src="broker.js"></script>\n<script src="assets/questions.js"></script>\n<script src="assets/runlog.js"></script>\n<script src="assets/adapter-local.js"></script>\n<script src="assets/rag.js"></script>\n'),
    "log.html": ("Log", LOG, '<script src="assets/runlog.js"></script>\n<script src="assets/log.js"></script>\n'),
    "video.html": ("Video and record", VIDEO, '<script src="assets/video.js"></script>\n'),
    "limits.html": ("Limits", LIMITS, ""),
}

if __name__ == "__main__":
    with open(os.path.join(ROOT, "assets", "questions.js"), "w", encoding="utf-8") as f:
        f.write("const QUESTIONS = " + json.dumps(questions.build(), separators=(",", ":")) + ";\n")
    with open(os.path.join(ROOT, "wiki", "corpus.json"), encoding="utf-8") as src, open(os.path.join(ROOT, "assets", "corpus.js"), "w", encoding="utf-8") as f:
        f.write("window.RAG_CORPUS = " + json.dumps(json.load(src), separators=(",", ":")) + ";\n")
    for fname, (title, body, scripts) in PAGES.items():
        with open(os.path.join(ROOT, fname), "w", encoding="utf-8") as f:
            f.write(page(fname, title, body, scripts))
        print("wrote", fname)
