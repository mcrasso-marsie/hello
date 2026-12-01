Feature: Longest-line word count in word-count output

Scenario: CLI prints four fields for a multi-line file
  Given  a UTF-8 file containing 'one two\nthree four five\nsix\n'
  When  wordcount is run with the path of that file
  Then  stdout is exactly 'words: 6 characters: 22 lines: 3 longest_line_words: 3' followed by a newline
  And  stderr is empty
  And  the exit status is 0
