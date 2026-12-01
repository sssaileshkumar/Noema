import sqlite3

from fastapi import APIRouter, Depends, HTTPException

from auth import get_current_user
from database import get_db
from schemas import LikeResponse, TweetCreate, TweetCreateResponse, TweetResponse

router = APIRouter()

TWEET_SELECT_SQL = """
    SELECT
        t.id,
        u.username,
        t.content,
        t.created_at,
        COUNT(l.id) AS likes,
        EXISTS (
            SELECT 1
            FROM likes my_like
            WHERE my_like.tweet_id = t.id AND my_like.user_id = ?
        ) AS liked_by_me
    FROM tweets t
    JOIN users u ON u.id = t.user_id
    LEFT JOIN likes l ON l.tweet_id = t.id
"""


def count_tweet_likes(db: sqlite3.Connection, tweet_id: int) -> int:
    row = db.execute(
        "SELECT COUNT(*) AS count FROM likes WHERE tweet_id = ?",
        (tweet_id,)
    ).fetchone()
    return row["count"]


@router.post("/tweets", response_model=TweetCreateResponse)
def create_tweet(data: TweetCreate, db: sqlite3.Connection = Depends(get_db), current_user: sqlite3.Row = Depends(get_current_user)):
    try:
        cursor = db.execute(
            "INSERT INTO tweets (content, user_id) VALUES (?, ?) RETURNING id, content, created_at",
            (data.content, current_user["id"])
        )
        new_tweet = cursor.fetchone()
        db.commit()

        return {
            "message": "Tweet created successfully",
            "tweet": {
                "id": new_tweet["id"],
                "username": current_user["username"],
                "content": new_tweet["content"],
                "created_at": new_tweet["created_at"],
                "likes": 0,
                "liked_by_me": False
            }
        }

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Could not create tweet"
        )


@router.get("/tweets", response_model=list[TweetResponse])
def get_tweets(db: sqlite3.Connection = Depends(get_db), current_user: sqlite3.Row = Depends(get_current_user)):
    user_id = current_user["id"] if current_user else None
    rows = db.execute(
        f"{TWEET_SELECT_SQL} GROUP BY t.id ORDER BY t.created_at DESC, t.id DESC",
        (user_id,)
    ).fetchall()
    return [dict(row) for row in rows]


@router.get("/tweets/{tweet_id}", response_model=TweetResponse)
def get_tweet(tweet_id: int, db: sqlite3.Connection = Depends(get_db), current_user: sqlite3.Row | None = Depends(get_current_user)):
    user_id = current_user["id"] if current_user else None
    tweet = db.execute(
        f"{TWEET_SELECT_SQL} WHERE t.id = ? GROUP BY t.id",
        (user_id, tweet_id)
    ).fetchone()

    if not tweet:
        raise HTTPException(
            status_code=404,
            detail="Tweet not found"
        )

    return dict(tweet)


@router.post("/tweets/{tweet_id}/like", response_model=LikeResponse)
def like_tweet(tweet_id: int, db: sqlite3.Connection = Depends(get_db), current_user: sqlite3.Row = Depends(get_current_user)):
    tweet = db.execute(
        "SELECT id FROM tweets WHERE id = ?",
        (tweet_id,)
    ).fetchone()

    if not tweet:
        raise HTTPException(
            status_code=404,
            detail="Tweet not found"
        )

    existing_like = db.execute(
        "SELECT id FROM likes WHERE user_id = ? AND tweet_id = ?",
        (current_user["id"], tweet_id)
    ).fetchone()

    if existing_like:
        db.execute(
            "DELETE FROM likes WHERE id = ?",
            (existing_like["id"],)
        )
        db.commit()

        return {
            "message": "Tweet unliked successfully",
            "liked": False,
            "likes": count_tweet_likes(db, tweet_id)
        }

    try:
        db.execute(
            "INSERT INTO likes (user_id, tweet_id) VALUES (?, ?)",
            (current_user["id"], tweet_id)
        )
        db.commit()

        return {
            "message": "Tweet liked successfully",
            "liked": True,
            "likes": count_tweet_likes(db, tweet_id)
        }

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Could not like tweet"
        )
