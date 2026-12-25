# Security policy

Do not put Hugging Face tokens, GitHub tokens, private article drafts, or other
secrets in issues, pull requests, example files, workflow inputs, or logs.
Report suspected vulnerabilities privately to the repository maintainers.

The model loader uses `trust_remote_code=True`, as required by upstream
IndicTrans2 checkpoints. Model IDs and immutable revisions are allow-listed in
`routing.py`. Review upstream model code and license changes before updating
those revisions. Do not accept arbitrary model IDs from user input.
