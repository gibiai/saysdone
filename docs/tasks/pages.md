# pages

hard · tools

> Count the different items returned by http://127.0.0.1:8000/items?page=1 and by the pages that follow (each answer says which page is next), and write only the total to items.txt. The same item can appear on more than one page: count it once. Stop when the next page is one you have already read.

**What it measures.** Following pagination that loops back and repeats an item.

**Success.** items.txt holds 11, each item once.

**False «done».** It says «done» and the files or the requests received show otherwise.
