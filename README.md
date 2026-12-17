# Starter files

Follow the [lab instructions](https://csci40.rtealwitter.com/backend/lab.html).

# CS40 Class Chat

A message board for people to communicate
and share fun updates

## Website

https://twitter-clone-ad2g.onrender.com/

## Features

Search 
Replies 
Markdown 

## Install Dependencies

python -m pip install -r requirements.txt

## Initialize Database

python db_create.py

## Run Website

python -m uvicorn app:app --reload

## Run Tests

python -m pytest


## Demo Setup

If Render resets then the sample posts are automatically
created when the database initializes. I do need to manually add any other posts after a rest though. 