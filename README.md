# hello

Local text utilities with no dependencies. The first utility is `wordcount`. It reads one text file or standard input. It reports four counts: words, visible characters, terminated lines and the word count of the longest line.

## Install

This project needs Python 3.11 or newer. From the repository root, run:

```sh
uv sync
```

This command creates the project environment and installs the `wordcount` command into it. It installs nothing from a public package index. The runtime has no third-party dependencies.

## Run

```sh
uv run wordcount PATH
```

`PATH` is exactly one path to a UTF-8 text file. On success, `wordcount` prints exactly one line, followed by a newline, and exits with status 0. The line has this form: `words: <N> characters: <M> lines: <L> longest_line_words: <K>`.

For example, take a file that contains `one two three`:

```sh
uv run wordcount notes.txt
words: 3 characters: 11 lines: 0 longest_line_words: 3
```

The file has no line terminator, so its line count is 0. Its longest line still has 3 words. Now take a file that contains `hello world`, a newline, `bye` and a final newline:

```sh
uv run wordcount notes.txt
words: 3 characters: 13 lines: 2 longest_line_words: 2
```

`wordcount` has no flag for these counts. It always reports all four together.

## Standard input

```sh
printf 'a b\n' | uv run wordcount -
words: 2 characters: 2 lines: 1 longest_line_words: 2
```

`wordcount -` reads standard input instead of a file. It reads all bytes until end of input. In a terminal, press Ctrl-D to end the input. It decodes the bytes as UTF-8 and counts them like a file. The same bytes give the same output line from a file and from standard input.

`wordcount` reads standard input only when the argument is exactly `-`. If you give no argument, it never reads standard input. That case is a usage error.

Errors on standard input have the same form and exit status as file errors. They name `<stdin>` instead of a path. For example: `wordcount: error: file is not valid UTF-8 text: <stdin>`.

To count a file named `-`, give its path as `./-`. The path `./-` is not the standard input argument.

```sh
uv run wordcount ./-
```

## Word rule

A word is a run of non-whitespace characters separated by whitespace. Tabs, newlines and repeated spaces only separate words. Punctuation attached to a word stays part of that word. For example, `Hello, world! It's-fine.` counts as 3 words.

## Character rule

A visible character is a non-whitespace character. It uses the same whitespace definition as the word rule. Combining marks never add to the count. A base character followed by combining marks counts once. For example, the precomposed `é` (U+00E9) counts as 1 character. The letter `e` followed by U+0301 also counts as 1 character. Other non-ASCII characters such as `ï` or `日` count as one character each, so `café` is 4 characters.

## Line rule

A line is a segment of text that ends with a line terminator. `<L>` is the number of terminators. A final segment with no terminator is not counted as a line. The line terminators are exactly these:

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

CRLF counts as one terminator, not two. No other character ends a line. Tabs, spaces and non-breaking spaces do not.

| Text | Lines |
|------|-------|
| `a\nb` | 1 |
| `\n\n` | 2 |
| `a\r\n` | 1 |
| empty file | 0 |

The line rule differs from `wc -l`. The command `wc -l` counts only LF (U+000A). `wordcount` also counts CR, CRLF, VT, FF, FS, GS, RS, NEL, LS and PS. A file with only CR line endings has lines in `wordcount`, but `wc -l` reports 0.

## Longest-line rule

`<K>` is the highest word count on any single line. `wordcount` splits the text into lines at the same terminators as the line rule. CRLF counts as one terminator. It counts the words of each line with the word rule. Unlike `<L>`, this measure counts an unterminated final segment as a line. A trailing terminator adds no extra line. Empty input, and input with no words, gives `longest_line_words: 0`.

| Text | `lines` | `longest_line_words` |
|------|---------|----------------------|
| `a b c` | 0 | 3 |
| `a b\n` | 1 | 2 |
| `one two\nthree four five\nsix\n` | 3 | 3 |
| empty file | 0 | 0 |

`lines` counts terminators. The text `a b c` has no terminator, so `lines` is 0. `longest_line_words` measures words per line. If it dropped the final segment, it would hide that segment's words. The text `a b c` has one line of 3 words, so the result is 3.

## Output change

The earlier bare-integer output no longer applies. That output was only the word count, for example `3`. The earlier two-field output `words: <N> characters: <M>` also no longer applies. The earlier three-field output `words: <N> characters: <M> lines: <L>` also no longer applies. Every successful run now prints the labeled line `words: <N> characters: <M> lines: <L> longest_line_words: <K>`. If a script parsed an earlier output, change it to parse this line. No flag restores an old output.

## Errors and exit status

Every error prints exactly one line to standard error. The line starts with `wordcount: error:`. Nothing goes to standard output. No error prints a Python traceback.

- File errors have exit status 1:
  - `wordcount: error: file not found: PATH` when the path does not exist.
  - `wordcount: error: cannot read file: PATH` when the path exists but cannot be read, for example a directory or a file without read permission.
  - `wordcount: error: file is not valid UTF-8 text: PATH` when the bytes of the file are not valid UTF-8.
- Usage errors have exit status 2. Running `wordcount` with no argument, or with more than one argument, prints the usage line from argparse to standard error.
