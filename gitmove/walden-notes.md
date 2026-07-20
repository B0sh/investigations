Prompt:

> Create a new investigation folder called "gitmove"

> I want you to demonstrate that if a file is created with some contrent, and that file is moved into a new folder , and then finally there is another edit, that the git history will be preserved. Also show that if you make that commit and move the file at the same time that history won't be preserved. I read a comment saying thats how git worked but I'm not 100% sure so I want a demonstration


Ok so I guess the comment was right. Case #3 also shows a rename can be preserved if you dont modify that much in the code but if I want to do a folder restructuring I can still keep git history.

Also tested git blame in case 1 on my Zed editor and confirmed that line by line commit history is preserved

cool!
