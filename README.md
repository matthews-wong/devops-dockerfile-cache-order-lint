# devops-dockerfile-cache-order-lint

A small stdlib-only Python linter that flags Dockerfiles whose instruction
order defeats the layer cache.

The classic mistake: `COPY . .` before `npm ci` or `pip install`. Any source
edit invalidates the copy layer, so dependencies are reinstalled on every
build. Copying only the manifest first keeps the install layer cached until
the manifest changes.

## Rules

| id         | meaning |
|------------|---------|
| `CACHE001` | a broad `COPY`/`ADD` of the build context runs before a dependency install in the same stage |
| `CACHE002` | a dependency install runs without any manifest copied before it |

## Usage

```sh
python3 -m cacheorder Dockerfile [more files...]
```

Exit status is 0 when clean, 1 when a finding is reported, 2 on bad input.

## Validate

```sh
make validate
```
