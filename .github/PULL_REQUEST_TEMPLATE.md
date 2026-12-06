## Summary

Describe the change, its architectural context, and linked issue(s).

## Checklist

- [ ] Multi-tenant isolation (`tenant_id` / RLS) preserved on all new queries and endpoints
- [ ] No hardcoded secrets or credentials committed
- [ ] `npm run lint`, `npm run typecheck`, `npm run build` pass
- [ ] `ruff check`, `mypy`, `pytest` pass
- [ ] Documentation in `docs/` updated if contracts or architecture changed
