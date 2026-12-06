# Shell

The shell is zsh: an unquoted `$VAR` does not word-split, so use arrays for argument lists. A word starting with `=` expands, so `echo ======` fails: quote it.
