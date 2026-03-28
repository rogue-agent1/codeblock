# codeblock

Extract, count, run, and inject code blocks from markdown files.

## Usage

```bash
# Extract all code blocks
python3 codeblock.py extract README.md

# Filter by language
python3 codeblock.py extract README.md --lang python

# Count blocks by language
python3 codeblock.py count README.md

# Run a code block (Python, Bash, Node)
python3 codeblock.py run README.md --block 1

# Replace block content from file
python3 codeblock.py inject README.md --block 1 --source output.py
```

## Zero dependencies. Single file. Python 3.8+.
