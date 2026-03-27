## Summary

- What changed?
- Why is this needed?

## Verification

- [ ] `python -m scripts.demo_minimal_chain`
- [ ] `python -m scripts.demo_websocket_chain`
- [ ] `python -m unittest discover -s tests -v`

List any commands you actually ran and the outcome.

## Scope

- [ ] Protocol schema
- [ ] SDK
- [ ] Connector
- [ ] Host adapter
- [ ] Demo / scripts
- [ ] Tests
- [ ] Documentation

## Generic Contract Check

- [ ] This change preserves a generic adapter boundary.
- [ ] This change does not let a single host redefine the shared contract.

## Notes

- Any behavior changes, follow-up work, or compatibility concerns.
