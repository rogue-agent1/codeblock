#!/usr/bin/env python3
"""codeblock - Extract code blocks from Markdown. Zero deps."""
import sys,re
def main():
    text=open(sys.argv[1]).read() if len(sys.argv)>1 else sys.stdin.read()
    lang=sys.argv[2] if len(sys.argv)>2 else None
    blocks=re.findall(r'```(\w*)\n(.*?)```',text,re.DOTALL)
    for i,(blang,code) in enumerate(blocks):
        if lang and blang!=lang:continue
        if len(blocks)>1:print(f'--- Block {i+1} ({blang or "plain"}) ---')
        print(code.rstrip())
        if len(blocks)>1:print()
    sys.stderr.write(f'{len(blocks)} code blocks found\n')
if __name__=='__main__':main()
