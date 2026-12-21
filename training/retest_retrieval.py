"""Use the unchanged five-way runner and write to a new directory."""
import five_way as bench
import sys, subprocess

bench.OUT=bench.OUT.parent/'retrieval-v2'
bench.OUT.mkdir(exist_ok=True)
if __name__=='__main__':
    if len(sys.argv)==3:
        bench.run(*sys.argv[1:])
    else:
        for arm in ('tuned-rag','agent'):
            for model in bench.MODELS:
                subprocess.run([sys.executable,__file__,model,arm],check=True)
