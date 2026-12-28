from typing import Literal
from fastapi import Depends, File, Form, UploadFile, Response
from pydantic import BaseModel, Field
import studio
import blind
from local import application, database, require

app = application("Design Pick", studio.initialize, blind.migrate, studio.migrate)
app.version = "1.0.0"


class Encoder(BaseModel):
    version: str


@app.post("/api/{key}/encoder")
def select_encoder(key: int, data: Encoder, db=Depends(database)):
    return studio.switch(db, key, data.version)


class Brief(BaseModel):
    name: str = Field(min_length=1, max_length=60)


class Note(BaseModel):
    note: str = Field(max_length=2000)


class Review(BaseModel):
    choice: Literal["A", "B", "tie", "skip"]
    teach: bool


@app.get("/api/briefs")
def briefs(db=Depends(database)):
    return [dict(r) for r in db.execute("SELECT * FROM brief ORDER BY id")]


@app.post("/api/briefs")
def create(data: Brief, db=Depends(database)):
    require(data.name.strip(), "Give the brief a name.", 422)
    return {"id": db.execute("INSERT INTO brief(name) VALUES(?)", (data.name.strip(),)).lastrowid}


@app.post("/api/{key}/note")
def annotate(key: int, data: Note, db=Depends(database)):
    require(db.execute("UPDATE brief SET note=? WHERE id=?", (data.note, key)).rowcount)
    return {"saved": True}


@app.get("/api/{key}/assessments")
def assessments(key: int, db=Depends(database)):
    return blind.summary(db, key, studio.gallery(db, key))


@app.post("/api/{key}/assessments")
def export_sheet(key: int, db=Depends(database)):
    return blind.create(db, key, studio.gallery(db, key))


@app.post("/api/{key}/assessments/return")
def accept_order(key: int, order: list[str], db=Depends(database)):
    require(4 <= len(order) <= 64 and all(len(code) == 12 for code in order), "Invalid IDs.", 422)
    return blind.submit(db, key, studio.gallery(db, key), order)


@app.get("/api/{key}/gallery")
def gallery(key: int, db=Depends(database)):
    return studio.gallery(db, key)


@app.post("/api/{key}/images")
def upload(key: int, name: str = Form(max_length=80), family: str = Form(max_length=64),
           file: UploadFile = File(), db=Depends(database)):
    return {"id": studio.add(db, key, name, family, file.file.read(8_000_001))}


@app.get("/api/{key}/images/{image}")
def serve(key: int, image: int, db=Depends(database)):
    row = db.execute("SELECT raw,mime FROM asset WHERE id=? AND brief=?", (image, key)).fetchone()
    require(row)
    return Response(content=row["raw"], media_type=row["mime"])


@app.delete("/api/{key}/images/{image}")
def delete(key: int, image: int, db=Depends(database)):
    studio.remove(db, key, image)
    return {"removed": image}


@app.post("/api/{key}/pairs")
def pair(key: int, ids: tuple[int, int] | None = None, db=Depends(database)):
    return studio.present(db, key, ids)


@app.post("/api/{key}/pairs/{review}")
def respond(key: int, review: int, data: Review, db=Depends(database)):
    studio.choose(db, key, review, data.choice, data.teach)
    return {"saved": True}


@app.delete("/api/{key}/lessons/{review}")
def forget(key: int, review: int, db=Depends(database)):
    studio.withdraw(db, key, review)
    return {"removed": review}
