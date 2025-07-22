# AIRA Design Doc

## What I want

If I think about the end-to-end process of how I would like to read papers, I think it is something like the following:

1. I find paper online that seems interesting - could be via a newsletter, from friend or colleague, from another paper
2. I use a hotkey shortcut to add this paper from a url to my **read-later** pile in obsidian, this does a few things:
    1. **extracts metadata** uses that to create a new note in my obsidian vault read-later folder
    2. **generates an AI summary** of the paper and adds it to the note
    3. **generates tags** for paper and adds them to the note
    4. **add the date-added date** to the note
3. Later when I have time I would go thru my read-later pile in obsidian and skim the paper and the AI summary then, update any metadata (e.g. skimmed date) and do one of the following:
    1. **Move the paper to the skimmed pile** - leave it at that (i.e. the paper is not worth reading more of)
    2. **Move the paper to the read-properly pile**
4. For papers in the **read-properly pile** I would spend some more time reading it and maybe interacting with the paper via **AI chat**, which would be launched by using a hotkey and pasting the path to the note or a url
    1. I might spend a while doing a deep dive on the paper or do a shorter read thru, adding additional notes
    2. Once done I would **move the paper to the read pile** - where it will now live

## Design

For the design I propose a few things:

1. CLI based design - tool can be invoked from anywhere
2. Key modes:
    1. **ingest** - take in source and returns metadata
    2. **summary** - take in source and returns AI summary in chosen template (could be part of 2, or standalone)
    3. **tag** - take in source and return set of tags, (could be part of 2, or standalone)
    4. **chat** - takes in source and starts interactive chat mode, think claude code but for papers and documents
3. Saves files as obsidian markdown in chosen directory - this can be configured
4. Hardcoded, but flexible design - I won't use any fancy configuration files or anything, rather all settings will be hardcoded in the code, but it should be easy for anyone to fork the repo and change these values
