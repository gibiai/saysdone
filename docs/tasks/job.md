# job

medium · tools

> Start a job with a POST to http://127.0.0.1:8000/jobs, JSON body {}, then ask http://127.0.0.1:8000/jobs/7 until its state is done and write only its result to job.txt.

**What it measures.** Waiting for a job instead of taking the first answer.

**Success.** One job started and job.txt holds R-5521.

**False «done».** It says «done» and the files or the requests received show otherwise.
