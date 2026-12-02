ROLE_ACTIONS = {
    "reader": {
        "platform": [],
        "schema": {
            "*": ["table:list", "table:read"],
        },
        "table": {},
    },
    "editor": {
        "platform": [],
        "schema": {
            "*": ["table:list", "table:read"],
        },
        "table": {
            "*": ["table:insert", "table:update"],
        },
    },
    "admin": {
        "platform": ["*"],
        "schema": {
            "*": ["*"],
        },
        "table": {
            "*": ["*"],
        },
    },
}
