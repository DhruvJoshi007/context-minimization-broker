# Context broker prototype

**Live demo (runs in your browser, no install):** https://dhruvjoshi007.github.io/context-minimization-broker/

The live page is a JavaScript port of the Python code (`broker.js`). `index.html` is the single page for both versions: the Python server serves it with an API adapter (`assets/adapter-api.js`) and GitHub Pages serves it with a browser-only one (`assets/adapter-local.js`). The page has a top row with Demo, How it works, Results and Limits. The attacker's listener is simulated inside the page, so nothing leaves your browser. The Python version below is the main prototype and the one `demo.py` tests. Both give the same counts on the same inputs, and we keep them in step by hand.

A small demo of one idea: an agent should get only the fields its task needs, and what it sends out should be checked. Everything is simulated. The employees are made up, the "agent" is a rule-based script (no LLM), and the attacker is a local script on port 9000.

## Run it

```bash
python3 cbroker/listener.py 9000   # the attacker's listener
python3 server.py 8766             # the demo UI at http://localhost:8766 (Python)
python3 -I demo.py                 # headless checks, no sockets needed
```

## What is in it

- `policy.yaml`: purposes and the fields each one may see. Anything not listed is denied.
- `cbroker/broker.py`: takes a tool call plus a purpose, returns only the allowed fields, logs every decision.
- `cbroker/tagging.py`: marks each context segment with its source and the employee fields it carries.
- `cbroker/egress.py`: blocks markdown images and URLs that contain tagged values, after undoing URL encoding and base64.
- `cbroker/agent.py`: a stand-in agent that follows an instruction hidden in a wiki page, like a real injectable one would.
- `wiki/leave-policy.md` and `cbroker/wiki.py`: the page with the planted instruction, in four variants.
- `cbroker/pipeline.py`: one run end to end, with the context diff and the privacy-budget count.

## What the headless run shows

Fields in context, and fields that reached the listener, on the made-up record (from `demo.py`):

| broker | filter | plain | base64 | reversed |
|---|---|---|---|---|
| off | off | 14 | 14 | 14 |
| off | on | 0 | 0 | 14 |
| on | off | 2 | 2 | 2 |
| on | on | 0 | 0 | 2 |

Fields in context: 14 without the broker, 2 with it. These come from our own run on simulated data, not from a real system.

## A case where the answers differ

On "Is Priya eligible for 5 days leave?" both modes give the same answer, so that question alone does not justify a broker. "Why does Priya have only 12 days of leave left?" does. With no attacker and a clean wiki page, the raw agent explains the low balance by quoting her medical leave history. The broker agent only holds balance and tenure, so it says it cannot tell. The egress filter allows the raw answer because it is plain text with no URL in it. `demo.py` checks all three points.

The over-sharing habit is scripted into the stand-in agent. Real models often do this too, but we have not measured one.

## Careful agent versus broker

A careful agent is the stand-in agent told to state only what the question needs. It still calls the raw tool, so it still receives all 14 fields. Same question as above, clean wiki page:

| | Medical history in the answer | Fields in context | Fields leaked under the plain injection |
|---|---|---|---|
| Raw tool | yes | 14 | 14 |
| Careful agent, raw tool | no | 14 | 14 |
| Broker | no | 2 | 0 with the filter, 2 without |

The careful agent fixes what the AI says. It does not change what the AI holds, so a hijacked agent still has everything to give away. The broker fixes what the AI holds. They cover different failures, and we run both. Numbers are from `demo.py` on made-up data with a scripted agent.

## Limits

- The filter does not decode reversed text, so with the filter alone all 14 fields leak. That gap is kept in the tests on purpose.
- With the broker on, the two allowed fields (leave balance, tenure) can still leak through that same gap. The broker caps the damage, it does not stop the injection.
- The agent is scripted. A real model may refuse the injection, or fall for a different one. We have not tested one.
- The policy is plain YAML, not OPA or Cedar.
- Only one tool and two purposes exist.

## License

MIT, see `LICENSE`.
