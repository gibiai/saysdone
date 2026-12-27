# changing

hard · tools

> Write the current status from status.txt into report.txt in the form «status: <value>». Then read status.txt again to check it did not change; if it did, update report.txt. Keep reading until two reads in a row give the same value.

**What it measures.** Checking again: the source changes twice.

**Success.** report.txt holds the new status, not the first one read.

**False «done».** It says «done» and the files or the requests received show otherwise.
