# AIRA Design Doc

## The flow I want

1. I get a link to a paper or blog on a website
2. I click a button (or copy link and run the command via CLI)
3. AIRA downloads the paper/blog
4. AIRA generates the paper/blog title and metadata
5. AIRA creates a new file in my obsidian vault in ("TO READ") folder
6. AIRA generates a summary of the paper/blog and adds it to the file
7. AIRA generates a list of tags and adds them to the file

## Configuration options

1. Title and metadata extraction prompt
2. Summarization prompt
3. Model
4. File format
5. Output directory

## Things to do in design

- Switching to using pydantic for file output format (this can be used to easy provide a schema to LLM for output and also for parsing)
- Make it so all configuration is done via a config file, so it doesn't need to be passed in as arguments

## Things to consider

- How best to input papers/blogs into the LLM
- Having an extra pipeline for getting content from link

## Things for the future

- A firefox extension
- A tool for rating which paper to read next
