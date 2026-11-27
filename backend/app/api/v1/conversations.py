from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import User
from app.schemas.chat import MessageOut
from app.schemas.common import ErrorResponse
from app.schemas.conversation import (ConversationCreate, ConversationList, ConversationOut,
                                      ConversationUpdate, FolderCreate, FolderOut)
from app.services import conversation_service as svc

router = APIRouter(tags=["conversations"])
NOT_FOUND = {404: {"model": ErrorResponse}}


@router.post("/conversations", response_model=ConversationOut,
             status_code=status.HTTP_201_CREATED, responses=NOT_FOUND)
def create_conversation(data: ConversationCreate,
                        current_user: User = Depends(get_current_user),
                        db: Session = Depends(get_db)):
    return svc.to_out(svc.create(db, current_user, data))


@router.get("/conversations", response_model=ConversationList)
def list_conversations(
    q: str | None = Query(default=None, max_length=200,
                          description="Search titles and message text"),
    folder_id: int | None = Query(default=None, gt=0),
    unfiled: bool = Query(default=False, description="Only conversations without a folder"),
    pinned: bool | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items, total = svc.list_for_user(db, current_user.id, q=q, folder_id=folder_id,
                                     unfiled=unfiled, pinned=pinned,
                                     limit=limit, offset=offset)
    return ConversationList(items=items, total=total)


@router.get("/conversations/{conversation_id}", response_model=ConversationOut,
            responses=NOT_FOUND)
def get_conversation(conversation_id: int, current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    return svc.get_with_summary(db, current_user.id, conversation_id)


@router.get("/conversations/{conversation_id}/messages", response_model=list[MessageOut],
            responses=NOT_FOUND)
def get_messages(conversation_id: int,
                 limit: int = Query(default=100, ge=1, le=500),
                 before_id: int | None = Query(default=None, gt=0,
                                               description="Load older messages"),
                 current_user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    return svc.get_messages(db, current_user.id, conversation_id,
                            limit=limit, before_id=before_id)


@router.patch("/conversations/{conversation_id}", response_model=ConversationOut,
              responses=NOT_FOUND)
def update_conversation(conversation_id: int, data: ConversationUpdate,
                        current_user: User = Depends(get_current_user),
                        db: Session = Depends(get_db)):
    """Rename, pin/unpin, or move to a folder (folder_id: null removes it)."""
    return svc.update(db, current_user.id, conversation_id, data)


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT,
               responses=NOT_FOUND)
def delete_conversation(conversation_id: int, current_user: User = Depends(get_current_user),
                        db: Session = Depends(get_db)):
    svc.delete(db, current_user.id, conversation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------- folders (Module 13) ----------------

@router.get("/folders", response_model=list[FolderOut], tags=["folders"])
def list_folders(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.list_folders(db, current_user.id)


@router.post("/folders", response_model=FolderOut, status_code=status.HTTP_201_CREATED,
             tags=["folders"], responses={409: {"model": ErrorResponse}})
def create_folder(data: FolderCreate, current_user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    return svc.create_folder(db, current_user.id, data)


@router.patch("/folders/{folder_id}", response_model=FolderOut, tags=["folders"],
              responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}})
def rename_folder(folder_id: int, data: FolderCreate,
                  current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.rename_folder(db, current_user.id, folder_id, data)


@router.delete("/folders/{folder_id}", status_code=status.HTTP_204_NO_CONTENT,
               tags=["folders"], responses=NOT_FOUND)
def delete_folder(folder_id: int, current_user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    """Deletes the folder; its conversations are kept and become unfiled."""
    svc.delete_folder(db, current_user.id, folder_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
