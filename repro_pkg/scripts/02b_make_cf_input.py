#!/usr/bin/env python3
"""把 ProteinMPNN 输出汇总为 ColabFold 复合物输入 FASTA。

用法: python 02b_make_cf_input.py <02_mpnn目录> <目标序列> <输出fasta>
说明: 新版 ProteinMPNN 每个 .fa 含一条 native (header 无 T=) + 若干设计序列
      (header 以 T= 开头)。设计序列即"设计链"的序列; 若含 "/" 则取最后一段(结合肽)。
"""
import os, sys, glob


def main():
    in_dir = sys.argv[1]
    target_seq = sys.argv[2]
    out_fasta = sys.argv[3]
    entries = 0

    with open(out_fasta, "w") as out:
        for fa in sorted(glob.glob(os.path.join(in_dir, "*", "seqs", "*.fa"))):
            name = os.path.basename(os.path.dirname(os.path.dirname(fa)))
            lines = open(fa).read().splitlines()
            for i, line in enumerate(lines):
                if not line.startswith(">T="):
                    continue  # 跳过 native 等非设计条目
                sample = "1"
                for tok in line[1:].split(","):
                    if "sample=" in tok:
                        sample = tok.split("=")[1].strip()
                seq = lines[i + 1].strip() if i + 1 < len(lines) else ""
                binder = seq.split("/")[-1].upper()   # 取最后一个链 = 结合肽
                if len(binder) < 10:
                    continue
                out.write(f">{name}_{sample}\n{target_seq}:{binder}\n")
                entries += 1

    print(f">>> 生成 {entries} 条复合物输入 -> {out_fasta}")
    return 0 if entries > 0 else 1


if __name__ == "__main__":
    sys.exit(main())
