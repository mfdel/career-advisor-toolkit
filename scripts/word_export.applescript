-- Export a .docx to .pdf using locally installed Microsoft Word.
-- Usage: osascript scripts/word_export.applescript <abs_in.docx> <abs_out.pdf>

on closeAll()
  tell application "Microsoft Word"
    repeat while (count of documents) > 0
      close document 1 saving no
    end repeat
  end tell
end closeAll

on run argv
  with timeout of 600 seconds
    my closeAll()
    tell application "Microsoft Word"
      open file name (item 1 of argv)
      save as active document file name (item 2 of argv) file format format PDF
    end tell
  end timeout
  return "ok"
end run

