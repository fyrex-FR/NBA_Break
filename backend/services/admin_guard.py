"""Garde des routes qui modifient les données partagées (checklists, détection, odds, prix).

Même jeton que la suppression d'une checklist (`ADMIN_DELETE_TOKEN`, en-tête
`X-Admin-Token`). Sans jeton configuré côté serveur, l'écriture est refusée.

À poser sur toute nouvelle route d'écriture : `dependencies=[Depends(require_admin)]`.
Les lectures et les calculs (`/analyze`, `/odds/mapping/detect`, `/simulate/...`)
restent ouverts : BreakRadar, ShaksBreakBuilder et les overlays s'en servent sans jeton.
"""

import hmac
import os
from typing import Optional

from fastapi import Header, HTTPException


def require_admin(x_admin_token: Optional[str] = Header(None)) -> None:
    expected = os.getenv("ADMIN_DELETE_TOKEN", "")
    if not expected or not hmac.compare_digest((x_admin_token or "").encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="Token invalide.")
