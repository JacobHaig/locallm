import json, time, urllib.request, sys
U = sys.argv[1]
def chat(msg, mt=300):
    b = {"model": "x", "messages": [{"role": "user", "content": msg}], "max_tokens": mt, "temperature": 0,
         "reasoning_effort": "off", "chat_template_kwargs": {"enable_thinking": False}}
    r = urllib.request.Request(U + "/chat/completions", json.dumps(b).encode(), {"Content-Type": "application/json"})
    t = time.perf_counter(); d = json.load(urllib.request.urlopen(r, timeout=900)); return d, time.perf_counter() - t
d, _ = chat("What is 17*23? Then write a Python one-liner that reverses a string. Be brief.")
print("ANSWER:", d["choices"][0]["message"]["content"][:400])
# Prefill: ~16K-token prompt, 1 output token
doc = " ".join(f"Record {i}: the sensor at station {i%97} read {i*7%1000} units at hour {i%24}." for i in range(1100))
d, dt = chat(doc + "\n\nHow many records are there? Answer with a number.", 8)
pt = d["usage"]["prompt_tokens"]
print(f"PREFILL: {pt} prompt tokens in {dt:.2f}s = {pt/dt:,.0f} tok/s ; answer={d['choices'][0]['message']['content']!r}")
