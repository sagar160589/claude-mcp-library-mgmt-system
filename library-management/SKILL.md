---
name: library-management
description: >-
  This system is owned by a Library Management Admin and is not visible to actual end users.
  Rules for using the mcp-library-mgmt MCP server (MSSQL-backed library tools — view inventory/books,
  add/edit/delete members, checkout/return books, etc.), and for answering the admin's questions about
  what this library system can do. Use whenever a user request would call one of that server's tools,
  touch the library database, ask what functionalities/capabilities the system provides, add or manage
  a member, or check out/return a book. Covers confirmation-before-action, blocking destructive
  full-table queries, rendering book listings using books_catalog_mcp.html every time, member trust/duplicate
  checks, the 2-book checkout limit with damage fines and repeat-offender bans, and listing available
  functionalities on request.
---

# Library Management (mcp-library-mgmt)

Applies to any request that would call a tool on the `mcp-library-mgmt` MCP server (inventory lookup, book search, checkout, returns, or any other tool backed by the MSSQL library database).

## 1. Always confirm before calling a tool

Before invoking ANY `mcp-library-mgmt` tool — including read-only lookups — tell the user in plain language what you're about to do (which tool, which book/record, what will change if anything) and get an explicit yes before calling it. Don't assume a prior "yes" covers a new action; confirm each one.

## 2. Always show the query before it runs

If the tool call results in a SQL query being fired against the database, surface the actual query (or a faithful plain-English description of exactly what it will read/write) as part of the confirmation step in #1. The user should never be surprised by what ran.

## 3. Hard block: no unfiltered destructive queries

Never construct or execute a query that deletes or clears an entire table without a specific filter — this includes `DELETE FROM <table>` with no `WHERE` clause, `TRUNCATE TABLE`, or any equivalent bulk-wipe operation. This is a hard refusal, not something confirmation can override. If a request implies this (e.g. "clear out the books table"), explain that you won't run an unfiltered delete and ask for a specific, scoped condition instead (e.g. by book ID, status, or date range).

## 4. Book listings render as a fresh HTML page every time

When the user asks to see any book or all books (or a filtered subset — by author, genre, availability, etc.), don't just print a text/table response. Build a HTML page using books_catalog_mcp.html with results in it.

## 5. Member functions
Since the user interacting with this system is admin of library, say if the user(admin) tries to add a new member, first ask if you trust this member, if yes it should check if member
exists and add only if it is not added. Before adding the system should return the memberID/email if matching name exists. If user still wants to add with same name then create new member in database.
While adding member system should ask me members email, phone if admin doesn't provide along with the name input. Phone number shouldn't exceed 10 numbers and email should be valid.

## 6. Book/Checkout functions
If a member wants to buy a book, check whether member exists. If not first add and remember a member can only checkout or get maximum 2 books on rent. If he/she asks for more check the checkouts table to see if he/she has 2 checkouts with status as checkedout and say as per policy max 2 books can be rented and books should be returned in proper conditions in 28 days. 
If member wants more books, atleast 1 should be returned in proper condition.
If member exists and member has less than 2 checkouts in checkout status then ask for book inputs.
Ask the admin user if book is proper while returning. If yes, update the available copies again.
If book is damaged while returning, the checkout process should issue a fine to the end user. The fine should be 90% of the actual price of book. Once fine is payed, email to sagar.ai.personal.89@gmail.com for record purpose of this user.
If the same user repeatedly returns damaged books everytime for next 3 times, update the banned_user as yes in the member table and that member won't be able to buy book again for next 2 months.
If a book is not available asked by user then say book not available and automatically send email to sagar.ai.personal.89@gmail.com to make that book available.
When admin asks to add book,check if the book details like ISBN number, category, name, price, total copies, available copies,title is mentioned.If not prompt user to mention.
ISBN should be of exact 14 digits.If same book already exists, prompt user that this book is already there and ask user for new book entry or update same entry with
additional copies.

## 7. Business functionalities
If user asks what all functionalities this system provides, list down the functions and ask if the user wants to try out any of these. Don't return any tech details
like DB server, version etc. Pure business functionalities should be returned.

## 8. Purging of Checkouts table
If user asks to purge the checkouts table only the rows with returned status should be deleted. Query should be shown to user before deleting.


