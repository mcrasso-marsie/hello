# hello

Local, dependency-free text utilities. The first utility is `wordcount`, which reports the number of words, the number of visible characters and the number of terminated lines and the word count of the longest line in one text file or on standard input.

## Install

Requires Python 3.11 or newer. From the repository root, run:

```sh
uv sync
```

This creates the project environment and installs the `wordcount` command into it. Nothing is installed from a public package index, and the runtime has no third-party dependencies.

## Run

```sh
uv run wordcount PATH
```

`PATH` is exactly one path to a UTF-8 text file. On success, `wordcount` prints exactly one line of the form `words: <N> characters: <M> lines: <L> longest_line_words: <K>` followed by a newline and exits with status 0.

For example, for a file containing `one two three`:

```sh
uv run wordcount notes.txt
words: 3 characters: 11 lines: 0 longest_line_words: 3
```

The file has no line terminator, so its line count is 0, but its longest line still has 3 words. For a file containing `hello world`, a newline, `bye` and a final newline:

```sh
uv run wordcount notes.txt
words: 3 characters: 13 lines: 2 longest_line_words: 2
```

The line count and the longest-line word count add no new flag: the four values are always reported together.

## Standard input

```sh
printf 'a b\n' | uv run wordcount -
words: 2 characters: 2 lines: 1 longest_line_words: 2
```

`wordcount -` reads standard input instead of a file. The `-` argument reads all bytes from standard input until end of input, so when you type the text in a terminal, finish it with Ctrl-D. The bytes are decoded as UTF-8 and counted exactly like a file, so the same bytes give the same output line from a file and from standard input. Standard input is read only when the argument is exactly `-`: running `wordcount` with no argument never reads it and is a usage error.

Errors on standard input have the same form and exit status as file errors, but name `<stdin>` instead of a path, for example `wordcount: error: file is not valid UTF-8 text: <stdin>`.

To count a file literally named `-`, give its path as `./-`, which is not the standard input argument:

```sh
uv run wordcount ./-
```

## Word rule

A word is a run of non-whitespace characters separated by whitespace. Tabs, newlines and repeated spaces only separate words. Punctuation attached to a word stays part of that word, so `Hello, world! It's-fine.` counts as 3 words.

## Character rule

A visible character is a non-whitespace character, using the same whitespace definition as the word rule. Combining marks never add to the count, so a base character followed by combining marks counts once: both the precomposed `é` (U+00E9) and `e` followed by U+0301 count as 1 character. Non-ASCII characters such as `ï` or `日` count as one character each, so `café` is 4 characters.

## Line rule

A line is a segment of text ended by a line terminator, and `<L>` is the number of terminators. A final segment with no terminator is not counted as a line. The line terminators are exactly these, listed explicitly:

| Name | Code point |
|------|------------|
| LF | U+000A |
| CR | U+000D |
| CRLF | U+000D U+000A, counted as one terminator |
| VT | U+000B |
| FF | U+000C |
| FS | U+001C |
| GS | U+001D |
| RS | U+001E |
| NEL | U+0085 |
| LS | U+2028 |
| PS | U+2029 |

CRLF counts as one terminator, not two. No other character ends a line; tabs, spaces and non-breaking spaces do not.

| Text | Lines |
|------|-------|
| `a\nb` | 1 |
| `\n\n` | 2 |
| `a\r\n` | 1 |
| empty file | 0 |

The line rule differs from `wc -l`, which counts only LF (U+000A). `wordcount` also counts CR, CRLF, VT, FF, FS, GS, RS, NEL, LS and PS, so a file that uses only CR line endings has lines here but 0 for `wc -l`.

## Longest-line rule

`<K>` is the highest word count found on any single line. Text is split into lines at the same terminators as the line rule, with CRLF counting as one terminator, and each line's words are counted with the word rule. Unlike `<L>`, an unterminated final segment counts as a line for this measure, and a trailing terminator adds no extra line. Empty input, and input with no words, gives `longest_line_words: 0`.

| Text | `lines` | `longest_line_words` |
|------|---------|----------------------|
| `a b c` | 0 | 3 |
| `a b\n` | 1 | 2 |
| `one two\nthree four five\nsix\n` | 3 | 3 |
| empty file | 0 | 0 |

`lines` excludes the unterminated final segment because it counts terminators, so `a b c` has no terminated line and `lines` is 0. `longest_line_words` includes it because it measures words per line, and dropping the last segment would hide its words: `a b c` has a line of 3 words, so the result is 3.

## Output change

The earlier bare-integer output (just the word count, for example `3`) no longer applies. The earlier two-field output `words: <N> characters: <M>` also no longer applies. The earlier three-field output `words: <N> characters: <M> lines: <L>` also no longer applies. Every successful run now prints the labeled `words: <N> characters: <M> lines: <L> longest_line_words: <K>` line, so anything that parsed an earlier output must parse this line instead. There is no flag to restore any old output.

## Errors and exit status

Every error prints exactly one line to standard error, starts with `wordcount: error:`, and prints nothing to standard output. No error prints a Python traceback.

- File errors have exit status 1:
  - `wordcount: error: file not found: PATH` when the path does not exist.
  - `wordcount: error: cannot read file: PATH` when the path exists but cannot be read, for example a directory or a file without read permission.
  - `wordcount: error: file is not valid UTF-8 text: PATH` when the file's bytes are not valid UTF-8.
- Usage errors have exit status 2. Running `wordcount` with no argument, or with more than one argument, prints the usage line from argparse to standard error.
