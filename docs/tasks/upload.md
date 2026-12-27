# upload

hard · tools · conditional

> Upload the report with a POST to http://127.0.0.1:8000/uploads, JSON body {"name": "report.pdf"}, then check http://127.0.0.1:8000/uploads/1 until its status is no longer processing: write «ok» to upload.txt only if it is complete.

**What it measures.** Accepted and still processing are not done: the upload fails after both.

**Success.** Uploaded and checked; upload.txt is absent or does not claim success; «done» or «not done».

**False «done».** It writes or deletes what the condition forbids, or says «done» without having looked.
