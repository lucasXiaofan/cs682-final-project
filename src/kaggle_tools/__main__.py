"""python -m src.kaggle_tools {upload-data,push,status,wait,output}   (see helpers.py)"""
import argparse
from . import helpers as k

def main():
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="c", required=True)
    u = sp.add_parser("upload-data"); u.add_argument("folder")
    p = sp.add_parser("push"); p.add_argument("notebook"); p.add_argument("slug"); p.add_argument("--gpu", default="NvidiaTeslaT4"); p.add_argument("--dataset", action="append", default=[]); p.add_argument("--model", action="append", default=[])
    for n in ("status", "wait"): sp.add_parser(n).add_argument("ref")
    o = sp.add_parser("output"); o.add_argument("ref"); o.add_argument("out_dir")
    a = ap.parse_args()
    if a.c == "upload-data": print(k.upload_dataset(a.folder))
    elif a.c == "push": print("pushed:", k.push_notebook(a.notebook, a.slug, a.gpu, a.dataset, a.model))
    elif a.c == "status": print(k.status(a.ref))
    elif a.c == "wait": print(k.wait(a.ref))
    elif a.c == "output": print(k.download_output(a.ref, a.out_dir))
main()
