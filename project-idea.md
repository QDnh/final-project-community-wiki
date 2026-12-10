We need to build a new Django application named Community Wiki. This application is a tool that will be used by a small, invite-only community of writers to search create, edit, and search wiki entries. Both the technology requirements and business requirements are outlined below.

Technology requirments:
- Python
- Django
- Django REST Framework (DRF)
- SQLite
- uv
- Ruff
- Tailwind CSS with DaisyUI using django-tailwind-cli
- HTMX (to minimize unnecessary page reloads)
- pytest

Business requirements:
- Must have one cohesive purpose.
- Users must be able to create an account.
- Users must be able to sign in (email, public username, password).
- There must be four tiers of accounts: unauthorized, authorized to view, authorized to create, and moderation.
- Staff must be able to set the access level of each account.
- Every new account must start as "unauthorized" and cannot view anything until community staff validates that the account belongs to a member of the community.
- Users "authorized to view" must be allowed to view all entries on the wiki, but are not allowed to add or edit entries. 
- Users "authorized to create" must be allowed to add, edit, and delete their own wiki entries; and must have the option to allow editing by other "authorized to create" users.
- Moderation (staff) users must be able to add, edit, and delete entries; and set the authorization tier of user accounts.
- Moderation users must be the only users who may delete entries that do not belong to them.
- Each entry must have its own page that stores information in the database.
- Entries must have a variety of fields for users to input information; including a minimum of name, image/icon, and creator.
- There must be different entry types such as characters, locations, items, abilities, etc.
- Each entry must have one poster (the user who posted the entry to the wiki).
- Each entry must be able to store multiple "entry authors" (who are allowed to edit the entry).
- Each entry must store the entiry's creation data; date created, date(s) edited, entry poster, and entry author section; displayed at the bottom of the entry page. 
- Authorized users must be able to browse wiki entries on the website; search feature, filtering (by entry type), sorting (by date created or date edited), and pagination.
- Application must be able to handle unsuccessful operations; must show a useful message.
