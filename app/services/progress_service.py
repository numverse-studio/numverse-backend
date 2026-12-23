from firebase_admin import firestore

def log_capture_result(uid: str, request_id: str, steps_count: int):
    db = firestore.client()
    doc = db.collection("captures").document(request_id)
    doc.set({
        "uid": uid,
        "steps_count": steps_count,
        "created_at": firestore.SERVER_TIMESTAMP,
        "status": "done",
    })
