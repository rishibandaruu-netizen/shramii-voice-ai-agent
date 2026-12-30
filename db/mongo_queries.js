// MongoDB: call_transcripts collection — one document per call.
// Document shape: { visit_id, customer_id, transcript, extracted_json,
//                   call_status, human_handoff, handoff_reason, decision_reason }

// Demo: one saved document
db.call_transcripts.findOne({ visit_id: "V1" });

// Demo query: all cases sent to a human (urgent, opt-out, unclear, RAG miss)
db.call_transcripts.find(
  { human_handoff: true },
  { visit_id: 1, customer_id: 1, call_status: 1, handoff_reason: 1 }
);
