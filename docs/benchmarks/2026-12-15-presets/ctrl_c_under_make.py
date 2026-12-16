import ctypes, subprocess, sys, time, os
sys.path.insert(0, r"<repo>\scripts"); import common as c
ctypes.windll.kernel32.SetConsoleCtrlHandler(None, False)
helper = ("import ctypes,sys;k=ctypes.windll.kernel32;k.FreeConsole();k.AttachConsole(int(sys.argv[1]));"
          "k.SetConsoleCtrlHandler(None,True);k.GenerateConsoleCtrlEvent(0,0);import time;time.sleep(1)")
D = os.path.dirname(os.path.abspath(__file__))
open(D + r"\child.py", "w").write("import time,sys\nf=open(r'%s\\child.log','a')\nprint('start',sys.argv[1:],file=f,flush=True)\ntry:\n  time.sleep(25)\n  print('ran to the end',file=f)\nexcept KeyboardInterrupt: print('KI',file=f)\n" % D)
fwd = D.replace("\\", "/")
open(D + r"\mk1", "w").write(f"a:\n\t@python {fwd}/child.py\nb:\n\t@exec python {fwd}/child.py\nc:\n\t@python {fwd}/child.py --x=\"$(ARGS)\"\n")
open(D + r"\mk2", "w").write(f"SHELL := cmd.exe\n.SHELLFLAGS := /c\na:\n\t@python {fwd}/child.py\n")
def t(name, cmd, n=1):
    open(D + r"\child.log", "w").close()
    p = subprocess.Popen(cmd, creationflags=0x08000000)
    time.sleep(3)
    for _ in range(n): subprocess.run([sys.executable, "-c", helper, str(p.pid)], capture_output=True)
    try: p.wait(6); r = f"exit {p.returncode}"
    except subprocess.TimeoutExpired: r = "STILL RUNNING"; subprocess.run(["taskkill","/F","/T","/PID",str(p.pid)],capture_output=True)
    time.sleep(.5); print(name, r, open(D + r"\child.log").read().split("\n"), flush=True)
open(D + r"\mk1", "w").write(f"ARGS ?=\nd:\n\t@python {fwd}/child.py --listen 127.0.0.1 --x='$(ARGS)'\n")
t("single empty", f"gmake -f {fwd}/mk1 d")
t("single args", f'gmake -f {fwd}/mk1 d ARGS="--vision off --ram 5"')
t("single args path", f'gmake -f {fwd}/mk1 d ARGS="--api-key-file C:\\Users\\x y\\k.txt"')
t("mingw32 args", f'mingw32-make -f {fwd}/mk1 d ARGS="--vision off --ram 5"')
