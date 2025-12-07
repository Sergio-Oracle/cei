-- Migration pour ajouter les colonnes IA aux réclamations
ALTER TABLE reclamations 
ADD COLUMN IF NOT EXISTS ia_decision TEXT,
ADD COLUMN IF NOT EXISTS ia_proposed_status VARCHAR(50),
ADD COLUMN IF NOT EXISTS ia_proposed_score FLOAT,
ADD COLUMN IF NOT EXISTS ia_proposed_grade TEXT,
ADD COLUMN IF NOT EXISTS ia_proposed_reason TEXT,
ADD COLUMN IF NOT EXISTS ia_processed_at TIMESTAMP;
