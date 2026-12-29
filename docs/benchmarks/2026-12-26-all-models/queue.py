"""The models that were only looked at before, and what the dashboard (`make dashboard`) still lacked (the user, 2026-12-26: "you also listed a whole bunch of
other models that I don't know if we've ever actually looked at ... make sure the rest of those benchmarks are completed as well").

  python scripts/awake.py python docs/benchmarks/2026-12-26-all-models/queue.py [groups] [--dry-run]

Every model gets the ten prompts of B-398, two runs each, on the newest engines. "off": no reasoning (Muse and Inkling: their lowest level), 768 tokens at
most in the four short tasks, with prompt reads. "8k": at most 8,192 thinking tokens, as in B-412, so that models can be compared with reasoning on.

The PC is shared with other sessions' builds on 2026-12-26, so the groups follow what each needs:

builds  Ornith again, exactly as measured on a quiet PC on 2026-12-25: do the builds next door change a test that sits on the card?
card    everything that sits on the card, beside the builds: Muse Glimmer 1.5 as GGUF (two sizes), for any card llama.cpp runs on; Inkling 2 Mini in two smaller
        files; Muse on Basalt main cd8df28. Each leaves 8 GiB of RAM to the others
fit     Muse IQ2_S took 12.2 GiB of the card with a 64K window, and 11.9 were free beside the user's programs: what makes it smaller, and what that costs
cpu     needs a quiet PC: the CPU use of the presets, which no earlier run recorded (three tasks, one run). Run twice: at 15:47 it only gave a mean over the whole
        test, which mixes reading with writing; from 16:40 on bench.py records both for every answer
repeat  needs a quiet PC: the speeds of the new presets again, because the "card" runs shared the CPU with builds
qwen4   Basalt main cd8df28 against the release v0.11.0 on `daily`, two alternating starts each
default Basalt main as the default? The accuracy sets and the 360K window, against the same runs of v0.11.0 on 2026-12-23
mistral Mistral 5 Nano, a 95B model at 2 bits, split between the card and RAM
l0xre   Muse in the pack L0xRE v0.2.3 (2026-12-25) made for 12 GB cards, with its drafter: its makers measured 11.2 to 11.4 GiB, muse-iq2s-64k takes 12.2
cores   needs a quiet PC: since Windows build 26300 (2026-12-28) background programs run on the slow cores unless they ask (B-441; common.keep_full_speed does). The same three
        tasks as cpu-ornith-tb2 and cpu-daily of 2026-12-26, with the fix and without: can results from both sides of the update be compared? `daily` needs 18.2 GiB of RAM;
        with 15.6 free on 2026-12-29 Muse with 6 of its 52 layers in RAM (fit-ngl46 of 2026-12-26) stands in for it. Two starts each, in turn
gaps    the ten prompts for Qwen4 on llama.cpp, which only had the six tasks (needs 21.5 GiB of RAM free). Muse STQ 3.0 was dropped: Muse IQ2_S without its drafter
        takes 1.6 GiB less of the card at the same speed
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "scripts"))
from jobs import job, main  # noqa: E402

MAIN, RELEASE, LLAMA, L0XRE = "basalt-cd8df28", "basalt-v0.11.0", "llamacpp-b13721", "l0xre-v0.2.3"  # the newest of each on 2026-12-26 11:12
NEW, NEW_LLAMA, NEW_L0XRE = "basalt-v0.12.0", "llamacpp-b13792", "l0xre-v0.3.1"  # released 2026-12-28 18:50 and 2026-12-29: found when the turn began at 01:48. v0.12.0 has everything of MAIN
TASKS = "prose,code,struct,edit,game,agent,tetris,kanban,api,bugfix"
SENTENCE = {"LLAMA_ARG_THINK_BUDGET_MESSAGE": "\n\nI have thought about this long enough; time to give my answer.\n"}
ONE_CARD = "-c 65536 -fitt 1024 --moe-cache-mib 0"  # Inkling as the preset runs it: whole on the card
DAILY = "--vision off --ram-reserve-mib 1024 --prefill 2048"  # as in B-398
MUSE_8K = "--answer-room 0 --reasoning-wrap-up bare --reasoning-budget-tokens 8192"


def run(group, name, config, runtime, flags, ram, vram, *args, env=None):
    return job(group, name, ram, vram, "matrix.py", "--configs", config, "--runtime", runtime, "--tag", f"@{name}", f"--engine-args={flags}", "--merge", *args, env=env)


def off(group, name, config, runtime, flags, ram, vram, reads="32768,120000", runs=2, env=None):
    return run(group, f"{name}-off", config, runtime, flags, ram, vram, "--workloads", TASKS, "--reasoning", "off", "--runs", runs, "--prefill", reads, env=env)


def on8k(group, name, config, runtime, flags, ram, vram, limit=8192, runs=2):
    budget = "" if "--reasoning-budget" in flags else f" --reasoning-budget {limit}"
    return run(group, f"{name}-{limit // 1024}k", config, runtime, flags + budget, ram, vram, "--workloads", TASKS, "--reasoning", "on", "--runs", runs, "--no-prefill",
               "--max-tokens", limit + 768, env=SENTENCE if budget else None)


def cpu(name, config, runtime, flags, ram, vram):
    return run("cpu", f"cpu-{name}", config, runtime, flags, ram, vram, "--workloads", "code,game,agent", "--reasoning", "off", "--runs", "1", "--no-prefill")


def cores(name, config, runtime, flags, ram, vram, starts=2):
    return [run("cores", f"cores-{name}-{how}-{i}", config, runtime, flags, ram, vram, "--workloads", "code,game,agent", "--reasoning", "off", "--runs", "1", "--no-prefill",
                env={"LOCALLM_FULL_SPEED": on}) for i in range(1, starts + 1) for how, on in (("asked", "1"), ("windows", "0"))]


def fit(name, flags):
    return run("fit", f"fit-{name}", "muse-gguf2:long", LLAMA, flags, 12, 10.5, "--workloads", "code,game,agent", "--reasoning", "off", "--runs", "1", "--prefill", "32768")


def loops(group, name, config, flags, ram, vram):
    return job(group, f"loops-{name}", ram, vram, "loopcheck.py", "--config", config, "--runtime", LLAMA, f"--engine-args={flags}", "--name", name)


def both(group, name, config, flags, ram, vram, reads):
    return [f(group, name, config, LLAMA, flags, ram, vram, *r) for f, r in ((off, (reads,)), (on8k, ()))]


JOBS = [
    run("builds", "ornith-beside-builds", "ornith:long", "llamacpp-b13709", "", 10, 10.0, "--workloads", "code,game,agent", "--reasoning", "off", "--runs", "2", "--no-prefill"),
    *both("card", "muse-iq2s-64k", "muse-gguf2:long", "-c 65536", 12, 11.8, "32768,60000"),  # what fits beside the user's programs: 11.9 GiB were free
    fit("draftkv8", "-c 65536 -ctkd q8_0 -ctvd q8_0"),
    fit("ub256", "-c 65536 -ctkd q8_0 -ctvd q8_0 -ub 256"),
    fit("32k", "-c 32768 -ctkd q8_0 -ctvd q8_0 -ub 256"),
    fit("nodraft-with-it", "-c 65536 --spec-type none"),
    fit("nodraft", "-c 65536 --spec-type none"),  # the run above still loaded the drafter; serve.py leaves its file out since
    fit("ngl46", "-c 65536 -ub 256 -ngl 46"),  # 6 of the 52 layers in RAM
    *both("card", "inkling-ora", "inkling-ora:64k", ONE_CARD, 10, 11.8, "32768,60000"),
    # Beside the user's programs these two fit: Inkling Ora (10.9 GiB) and Muse without its drafter (9.8 GiB, at a third of the speed)
    off("card", "muse-iq2s-nodraft", "muse-gguf2:long", LLAMA, "-c 65536 --spec-type none", 12, 10.5, "32768,60000"),
    off("card", "inkling-ora-budget0", "inkling-ora:64k", LLAMA, ONE_CARD + " --reasoning-budget 0", 10, 11.8, "32768", env=SENTENCE),  # "off" for real (B-426)
    off("card", "muse-iq2s-budget0", "muse-gguf2:long", NEW_LLAMA, "-c 65536 --reasoning-budget 0", 10, 12.8, "32768", env=SENTENCE),
    loops("card", "inkling-ora", "inkling-ora:64k", "-fitt 1024 --moe-cache-mib 0", 10, 11.8),
    on8k("card", "muse-iq2s-nodraft", "muse-gguf2:long", LLAMA, "-c 65536 --spec-type none", 12, 10.5, limit=2048),
    off("card", "muse", "muse25:long", MAIN, "", 12.5, 14.3),
    on8k("card", "muse", "muse25:long", MAIN, MUSE_8K, 12.5, 14.3),
    *both("card", "muse-iq3xxs", "muse-gguf3:long", "", 12, 14.0, "32768,120000"),  # takes 13.4; with 13.5 free the guard stopped it at 18:04
    *both("card", "inkling-q2kxl", "inkling-q2:64k", ONE_CARD, 10, 12.5, "32768,60000"),
    off("card", "muse-iq2s-128k", "muse-gguf2:long", LLAMA, "", 12, 13.2),
    loops("card", "muse-iq2s", "muse-gguf2:long", "-c 65536", 12, 12.8),
    off("l0xre", "muse-l0xre", "muse-l0xre:64k", L0XRE, "", 10, 11.9, "32768,60000"),  # its makers saw 11.4 at the peak
    on8k("l0xre", "muse-l0xre", "muse-l0xre:64k", L0XRE, "", 10, 11.9),
    off("l0xre", "muse-l0xre-low", "muse-l0xre:64k", L0XRE, "--low-vram on", 10, 11.7, "60000", runs=1),
    job("l0xre", "loops-muse-l0xre", 10, 11.9, "loopcheck.py", "--config", "muse-l0xre:64k", "--runtime", L0XRE, "--engine-args=", "--name", "muse-l0xre", "--runs", "7"),
    # L0xRE ignored the limit of 8,192 in muse-l0xre-8k: does it keep one when it doesn't sample on the card? At most 2,048 thinking tokens; the write speed says what that costs
    run("l0xre", "muse-l0xre-limit", "muse-l0xre:64k", L0XRE, "--no-backend-sampling --reasoning-budget 2048", 10, 11.9, "--workloads", "code,game,bugfix", "--reasoning", "on", "--runs", "1",
        "--no-prefill", "--max-tokens", "2816", env=SENTENCE),
    # L0xRE v0.3.1 (2026-12-28) with the second version of its Muse file: half the distance from the full model, say its makers, at 0.2 GB more. Same tests as muse-l0xre
    off("l0xre2", "muse-l0xre2", "muse-l0xre2:64k", NEW_L0XRE, "", 10, 11.9, "32768,60000"),
    run("l0xre2", "muse-l0xre2-limit", "muse-l0xre2:64k", NEW_L0XRE, "--reasoning-budget 2048", 10, 11.9, "--workloads", "code,game,bugfix", "--reasoning", "on", "--runs", "1",
        "--no-prefill", "--max-tokens", "2816", env=SENTENCE),
    on8k("l0xre2", "muse-l0xre2", "muse-l0xre2:64k", NEW_L0XRE, "", 10, 11.9),  # v0.3.1 kept to 2,048 tokens (2,063), which v0.2.3 did not
    job("l0xre2", "loops-muse-l0xre2", 10, 11.9, "loopcheck.py", "--config", "muse-l0xre2:64k", "--runtime", NEW_L0XRE, "--engine-args=", "--name", "muse-l0xre2", "--runs", "7"),
    cpu("ornith", "ornith:long", LLAMA, "", 5, 10.0),
    cpu("nanbeige", "nanbeige:long", LLAMA, "-c 65536", 5, 10.5),
    cpu("minicpm", "minicpm:long", LLAMA, "", 5, 13.0),
    cpu("inkling", "inkling-gguf3x:long", LLAMA, ONE_CARD, 5, 13.0),
    cpu("bonsai", "bonsai:long", "", "", 5, 14.5),
    cpu("inkling-basalt", "inkling:long", MAIN, "", 17.5, 13.7),
    cpu("muse-iq2s", "muse-gguf2:long", LLAMA, "-c 65536", 5, 11.8),
    cpu("muse-iq2s-nodraft", "muse-gguf2:long", LLAMA, "-c 65536 --spec-type none", 5, 10.5),
    cpu("muse-iq2s-nodraft-128k", "muse-gguf2:long", LLAMA, "--spec-type none", 5, 11.0),  # the 128K window cost 0.5 GiB with the drafter
    cpu("inkling-ora", "inkling-ora:64k", LLAMA, ONE_CARD, 5, 11.8),
    # llama.cpp used 80% of the CPU while it read a long prompt that the card computes: fewer threads for reading, or threads that don't spin while they wait
    cpu("muse-iq2s-tb2", "muse-gguf2:long", LLAMA, "-c 65536 -tb 2 -tbd 2", 5, 11.8),
    cpu("muse-iq2s-poll0", "muse-gguf2:long", LLAMA, "-c 65536 --poll 0 --poll-batch 0", 5, 11.8),
    cpu("ornith-tb2", "ornith:long", LLAMA, "-tb 2", 5, 10.0),
    cpu("inkling-ora-tb2", "inkling-ora:64k", LLAMA, ONE_CARD + " -tb 2 -tbd 2", 5, 11.8),
    # serve.py passes -tb 2 since 20:01: the other presets with it
    cpu("minicpm-tb2", "minicpm:long", LLAMA, "", 5, 13.0),
    cpu("bonsai-tb2", "bonsai:long", "", "", 5, 14.5),
    # With 13.0 GiB of the card free on 2026-12-29 their 128K windows (13.0 and 14.5 GiB) don't fit (MiniCPM5: cores-minicpm64); the CPU share while reading doesn't hang on the window's size
    cpu("bonsai-tb2-64k", "bonsai:long", "", "-c 65536", 5, 12.2),
    cpu("nanbeige-tb2", "nanbeige:long", LLAMA, "-c 65536", 5, 10.5),
    cpu("muse-iq2s-nodraft-tb2", "muse-gguf2:long", LLAMA, "-c 65536 --spec-type none", 5, 10.5),
    cpu("muse-l0xre-tb2", "muse-l0xre:64k", L0XRE, "-tb 2 -tbd 2", 5, 11.9),  # its profile reads with 12 threads: 21% of the CPU
    cpu("muse", "muse25:long", MAIN, "", 7, 14.0),
    *cores("ornith", "ornith:long", LLAMA, "-tb 2", 5, 10.0),  # whole on the card
    # The first four (01:55 to 02:19) ran with 2 threads, which serve.py gave every model it counts as whole on the card: slow, and no test of the cores. Then with 15, as
    # Basalt has for Qwen4 (with all 24 every core is busy, whichever Windows picks), and once with llama.cpp's 24 as on 2026-12-26
    *cores("muse46", "muse-gguf2:long", LLAMA, "-c 65536 -ub 256 -ngl 46 -tb 2 -tbd 2", 12, 10.5),
    *cores("muse46-15t", "muse-gguf2:long", LLAMA, "-c 65536 -ub 256 -ngl 46 -t 15 -tb 15 -td 15 -tbd 15", 12, 10.5),
    *cores("muse46-24t", "muse-gguf2:long", LLAMA, "-c 65536 -ub 256 -ngl 46", 12, 10.5, starts=1),
    *cores("minicpm64", "minicpm:long", LLAMA, "-c 65536", 5, 12.2),  # on the card, but ~390 tokens a second: more work for the CPU between them
    *cores("daily", "stq25:long", MAIN, DAILY, 18.2, 13.7),  # part of the model on 15 CPU threads: the one that could suffer
    cpu("daily", "stq25:long", MAIN, DAILY, 18.2, 13.7),
    *(run("qwen4", f"daily-{v}-{i}", "stq25:long", rt, DAILY, 18.2, 13.7, "--workloads", TASKS, "--runs", "2", "--prefill", "32768,120000")
      for i in (1, 2) for v, rt in (("main", MAIN), ("release", RELEASE))),
    # The speeds of the new presets again, without the builds next door
    off("repeat", "inkling-ora-quiet", "inkling-ora:64k", LLAMA, ONE_CARD, 5, 11.8, "32768,60000"),
    off("repeat", "muse-iq2s-64k-quiet", "muse-gguf2:long", LLAMA, "-c 65536", 7, 13.0, "32768,60000"),
    off("repeat", "muse-iq2s-nodraft-quiet", "muse-gguf2:long", LLAMA, "-c 65536 --spec-type none", 7, 10.5, "32768,60000"),
    # Main wrote 7.5% faster on `daily` with the same programs, byte for byte: before it becomes the default, the 694 answers of 2026-12-23 and the 360K window of `long`
    # Answers, not speed, and short prompts: the accuracy test may start with 11.9 GiB of the card (the user's programs held 3.6 on 2026-12-27); `daily` itself gets 13.7.
    # Long prompts can't: with 12.1 GiB of the card and 19.3 of RAM the guard stopped main-recall at 135K tokens (07:21), as serve.py had said at start (off the SSD up to ~34K)
    run("default", "main-evals-off", "stq25:long", MAIN, DAILY, 18.1, 11.9, "--workloads", "", "--no-prefill",
        "--evals", "humaneval,math500,aime25", "--reasoning", "off"),
    run("default", "main-recall", "stq25:long", MAIN, DAILY, 18.1, 13.7, "--workloads", "", "--no-prefill", "--longctx", "131072", "--prefill-runs", "6", "--reasoning", "off"),
    *(run("default", f"v012-{i}", "stq25:long", NEW, DAILY, 18.2, 13.7, "--workloads", TASKS, "--runs", "2", "--prefill", "32768,120000") for i in (1, 2)),
    run("default", "v012-evals-off", "stq25:long", NEW, DAILY, 18.1, 11.9, "--workloads", "", "--no-prefill", "--evals", "humaneval,math500,aime25", "--reasoning", "off"),
    run("default", "v012-recall", "stq25:long", NEW, DAILY, 18.1, 13.7, "--workloads", "", "--no-prefill", "--longctx", "131072", "--prefill-runs", "6", "--reasoning", "off"),
    run("default", "v012-long360", "stq25:max", NEW, "--ram-reserve-mib 1024 --vision off --prefill 4096 --max-context 368640", 19.5, 13.7, "--workloads", "", "--prefill", "131072,330000",
        "--longctx", "262144,330000", "--reasoning", "off"),
    off("default", "v012-muse", "muse25:long", NEW, "", 12.5, 14.3),
    # The newest llama.cpp against b13721 (cores-ornith-asked, cpu-muse-iq2s-nodraft-tb2, muse-iq2s-64k-quiet), before it becomes the default
    *(run("newllama", f"b13792-{n}", config, NEW_LLAMA, flags, 7, vram, "--workloads", "code,game,agent", "--reasoning", "off", "--runs", "1", "--prefill", "32768")
      for n, config, flags, vram in (("ornith", "ornith:long", "", 10.0), ("muse-iq2s", "muse-gguf2:long", "-c 65536", 12.8), ("minicpm-64k", "minicpm:long", "-c 65536", 12.2), ("inkling-ora", "inkling-ora:64k", ONE_CARD, 11.8))),
    run("default", "main-long360", "stq25:max", MAIN, "--ram-reserve-mib 1024 --vision off --prefill 4096 --max-context 368640", 19.5, 13.7, "--workloads", "", "--prefill", "131072,330000",
        "--longctx", "262144,330000", "--reasoning", "off"),
    # Half in RAM, so slow: one answer a prompt
    # At 20:06 the guard stopped it: 14.7 GiB of RAM and 13.8 of the card for itself, and the user's programs came back beside it
    off("mistral", "mistral5", "mistral5:64k", NEW_LLAMA, "-fitt 1536", 18, 13.7, "32768", runs=1),
    on8k("mistral", "mistral5", "mistral5:64k", NEW_LLAMA, "-fitt 1536", 18, 13.7, limit=2048, runs=1),
    off("gaps", "qwen4-llamacpp", "llamacpp:h2h", NEW_LLAMA, "-fitt 2048", 21.5, 13.5, "32768,60000"),
]

if __name__ == "__main__":
    main(HERE, JOBS, sys.argv[1:])
