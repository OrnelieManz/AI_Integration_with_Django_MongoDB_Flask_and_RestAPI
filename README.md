# AI_Integration

Backends: Mongo Database and Django application

Frontend: JavaScript

microservice: Sentiment Analyzer AI

## Local Compose stack

Use a fresh checkout for this test stack. The Django image builds the React
frontend and collects static assets. Set `DJANGO_SECRET_KEY` in your shell to a
newly generated local key. Also set distinct, generated values for
MONGO_ROOT_PASSWORD and MONGO_APP_PASSWORD in your shell. Express receives the
application credential and MongoDB initializes a separate admin account.
If you already have a MongoDB volume, follow the migration steps below before
starting the updated stack. For a fresh volume, run:

```sh
docker compose -f server/database/docker-compose.yml up --build
```

Compose applies committed Django migrations before starting the web service.
The `django_data` volume holds the SQLite database for accounts and sessions.
Keep the volume and the runtime signing key across restarts. A first run with
this setup creates a fresh SQLite database. If you need accounts from an older
setup, back up and migrate that SQLite database before switching.

Open http://127.0.0.1:8000. Django is the only published service. Express,
MongoDB, and the sentiment service communicate on internal networks. For a fresh demo database, open another terminal with
the same Compose
environment and load the dealership reference data explicitly:

```sh
docker compose -f server/database/docker-compose.yml exec api npm run seed:dealerships
```

Repeat the seed command whenever you need to insert missing reference rows.
It preserves existing dealerships and reviews. Reviews begin empty on a fresh
volume and are created through the app. If an older volume contains duplicate
dealership IDs, the seed stops when creating the unique index. Resolve those
duplicates before retrying.


### Enable authentication on an existing MongoDB volume

The MongoDB image runs initialization scripts only for a fresh volume.
For an existing unauthenticated stack, use the previous Compose version and
the same Compose project name. Stop Django and Express to prevent writes,
leaving MongoDB running on its private network. Run mongodump inside the MongoDB
container, copy the archive to a private location outside the repository, and
verify the backup with a restore into a separate test volume.

Open mongosh inside the old MongoDB container and create the accounts using the
same generated passwords you will give Compose. The prompts keep values out of
the commands. If either account already exists, verify its credentials and
roles instead of creating it again.

```javascript
db.getSiblingDB('admin').createUser({
  user: 'dealership_admin', pwd: passwordPrompt(),
  roles: [{ role: 'root', db: 'admin' }],
});
db.getSiblingDB('dealershipsDB').createUser({
  user: 'dealership_app', pwd: passwordPrompt(),
  roles: [{ role: 'readWrite', db: 'dealershipsDB' }],
});
```

Stop the old stack without requesting volume removal. Start the updated stack
using the same project name and volume, then verify the application can read
and write its existing data before resuming use.


### Refresh build dependencies

- For Django and Flask, edit the service's requirements.txt and resolve it with
  Python 3.12 in a clean environment. Record exact direct and transitive
  versions in its requirements.lock, keeping any platform markers. Reinstall
  from the lock using pip install --only-binary=:all: -r requirements.lock and
  run pip check and the service tests. Check both Linux and Windows when
  changing platform-sensitive dependencies.
- For Express, run npm install --package-lock-only from server/database with
  the project's Node 22 version, then verify with npm ci and npm test. React
  maintains its separate existing lockfile under server/frontend.
- Review base-image updates together with their registry digests. The default
  MongoDB image is pinned to the 8.0 series for fresh volumes. For an existing
  volume, confirm its running MongoDB version and feature compatibility before
  starting the updated stack. Set MONGO_IMAGE to a reviewed image compatible
  with that volume, back up the data, and test upgrades separately. Keep that
  override in the environment for subsequent Compose commands.


### Express image security findings

The Express image uses npm 12.2.3 for builds and the dealership seed command.
This replaces the base image's bundled npm 10.9.9, which included
cross-spawn 7.0.6. The updated npm package omits cross-spawn. The advisory
describes an issue specific to Windows batch-file execution.
[GitHub advisory](https://github.com/advisories/GHSA-ghv9-86vm-4v8m)

Trivy can report CVE-2023-45853 against Bookworm's zlib1g using the source
package status. Debian documents that its Bookworm zlib source does not
build the affected MiniZip code, and the zlib1g binary package file list
contains libz and documentation. The finding is inapplicable to that binary
package. Reassess if the base distribution or package changes.
[Debian advisory](https://security-tracker.debian.org/tracker/CVE-2023-45853)
[Bookworm package file list](https://packages.debian.org/bookworm/amd64/zlib1g/filelist)
