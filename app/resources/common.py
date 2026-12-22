from flask import request


def paginate(query, serializer):
    page = max(request.args.get("page", 1, type=int), 1)
    per_page = min(max(request.args.get("per_page", 25, type=int), 1), 100)
    p = query.paginate(page=page, per_page=per_page, error_out=False)
    return {"items": [serializer(i) for i in p.items], "page": p.page, "per_page": per_page,
            "total": p.total, "pages": p.pages}
