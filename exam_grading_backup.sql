--
-- PostgreSQL database dump
--

\restrict HAON2lT3thQaPjRQ0JMNHmojwrucdLGSUOWIRG7i2gcdtWMyDPBiegdJhfMavYI

-- Dumped from database version 14.19 (Ubuntu 14.19-0ubuntu0.22.04.1)
-- Dumped by pg_dump version 14.19 (Ubuntu 14.19-0ubuntu0.22.04.1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: reclamationstatus; Type: TYPE; Schema: public; Owner: exam_user
--

CREATE TYPE public.reclamationstatus AS ENUM (
    'PENDING',
    'IN_REVIEW',
    'RESOLVED',
    'REJECTED'
);


ALTER TYPE public.reclamationstatus OWNER TO exam_user;

--
-- Name: userrole; Type: TYPE; Schema: public; Owner: exam_user
--

CREATE TYPE public.userrole AS ENUM (
    'ADMIN',
    'PROFESSOR',
    'STUDENT'
);


ALTER TYPE public.userrole OWNER TO exam_user;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: correction_history; Type: TABLE; Schema: public; Owner: exam_user
--

CREATE TABLE public.correction_history (
    id integer NOT NULL,
    paper_id integer NOT NULL,
    corrector_id integer NOT NULL,
    old_score double precision,
    new_score double precision,
    old_grade text,
    new_grade text,
    reason text,
    created_at timestamp without time zone
);


ALTER TABLE public.correction_history OWNER TO exam_user;

--
-- Name: correction_history_id_seq; Type: SEQUENCE; Schema: public; Owner: exam_user
--

CREATE SEQUENCE public.correction_history_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.correction_history_id_seq OWNER TO exam_user;

--
-- Name: correction_history_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: exam_user
--

ALTER SEQUENCE public.correction_history_id_seq OWNED BY public.correction_history.id;


--
-- Name: ecs; Type: TABLE; Schema: public; Owner: exam_user
--

CREATE TABLE public.ecs (
    id integer NOT NULL,
    ue_id integer NOT NULL,
    code character varying(50) NOT NULL,
    name character varying(200) NOT NULL,
    cm integer,
    td integer,
    tp integer,
    tpe integer,
    vht integer,
    coefficient integer,
    is_active boolean,
    created_at timestamp without time zone
);


ALTER TABLE public.ecs OWNER TO exam_user;

--
-- Name: ecs_id_seq; Type: SEQUENCE; Schema: public; Owner: exam_user
--

CREATE SEQUENCE public.ecs_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.ecs_id_seq OWNER TO exam_user;

--
-- Name: ecs_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: exam_user
--

ALTER SEQUENCE public.ecs_id_seq OWNED BY public.ecs.id;


--
-- Name: formations; Type: TABLE; Schema: public; Owner: exam_user
--

CREATE TABLE public.formations (
    id integer NOT NULL,
    code character varying(50) NOT NULL,
    name character varying(200) NOT NULL,
    level character varying(50),
    department character varying(100),
    description text,
    is_active boolean,
    created_at timestamp without time zone
);


ALTER TABLE public.formations OWNER TO exam_user;

--
-- Name: formations_id_seq; Type: SEQUENCE; Schema: public; Owner: exam_user
--

CREATE SEQUENCE public.formations_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.formations_id_seq OWNER TO exam_user;

--
-- Name: formations_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: exam_user
--

ALTER SEQUENCE public.formations_id_seq OWNED BY public.formations.id;


--
-- Name: reclamations; Type: TABLE; Schema: public; Owner: exam_user
--

CREATE TABLE public.reclamations (
    id integer NOT NULL,
    paper_id integer NOT NULL,
    student_id integer NOT NULL,
    reason text NOT NULL,
    status public.reclamationstatus,
    response text,
    responded_by_id integer,
    created_at timestamp without time zone,
    updated_at timestamp without time zone
);


ALTER TABLE public.reclamations OWNER TO exam_user;

--
-- Name: reclamations_id_seq; Type: SEQUENCE; Schema: public; Owner: exam_user
--

CREATE SEQUENCE public.reclamations_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.reclamations_id_seq OWNER TO exam_user;

--
-- Name: reclamations_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: exam_user
--

ALTER SEQUENCE public.reclamations_id_seq OWNED BY public.reclamations.id;


--
-- Name: semesters; Type: TABLE; Schema: public; Owner: exam_user
--

CREATE TABLE public.semesters (
    id integer NOT NULL,
    formation_id integer NOT NULL,
    number integer NOT NULL,
    name character varying(100),
    total_credits integer,
    is_active boolean,
    created_at timestamp without time zone
);


ALTER TABLE public.semesters OWNER TO exam_user;

--
-- Name: semesters_id_seq; Type: SEQUENCE; Schema: public; Owner: exam_user
--

CREATE SEQUENCE public.semesters_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.semesters_id_seq OWNER TO exam_user;

--
-- Name: semesters_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: exam_user
--

ALTER SEQUENCE public.semesters_id_seq OWNED BY public.semesters.id;


--
-- Name: student_papers; Type: TABLE; Schema: public; Owner: exam_user
--

CREATE TABLE public.student_papers (
    id integer NOT NULL,
    subject_id integer NOT NULL,
    student_id integer NOT NULL,
    content text NOT NULL,
    grade text,
    score double precision,
    filename character varying(255),
    corrected_by_id integer,
    created_at timestamp without time zone,
    corrected_at timestamp without time zone
);


ALTER TABLE public.student_papers OWNER TO exam_user;

--
-- Name: student_papers_id_seq; Type: SEQUENCE; Schema: public; Owner: exam_user
--

CREATE SEQUENCE public.student_papers_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.student_papers_id_seq OWNER TO exam_user;

--
-- Name: student_papers_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: exam_user
--

ALTER SEQUENCE public.student_papers_id_seq OWNED BY public.student_papers.id;


--
-- Name: subjects; Type: TABLE; Schema: public; Owner: exam_user
--

CREATE TABLE public.subjects (
    id integer NOT NULL,
    title character varying(200) NOT NULL,
    content text NOT NULL,
    rubric text,
    filename character varying(255),
    creator_id integer NOT NULL,
    created_at timestamp without time zone,
    is_active boolean,
    ec_id integer
);


ALTER TABLE public.subjects OWNER TO exam_user;

--
-- Name: subjects_id_seq; Type: SEQUENCE; Schema: public; Owner: exam_user
--

CREATE SEQUENCE public.subjects_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.subjects_id_seq OWNER TO exam_user;

--
-- Name: subjects_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: exam_user
--

ALTER SEQUENCE public.subjects_id_seq OWNED BY public.subjects.id;


--
-- Name: ues; Type: TABLE; Schema: public; Owner: exam_user
--

CREATE TABLE public.ues (
    id integer NOT NULL,
    semester_id integer NOT NULL,
    code character varying(50) NOT NULL,
    name character varying(200) NOT NULL,
    credits integer,
    is_active boolean,
    created_at timestamp without time zone
);


ALTER TABLE public.ues OWNER TO exam_user;

--
-- Name: ues_id_seq; Type: SEQUENCE; Schema: public; Owner: exam_user
--

CREATE SEQUENCE public.ues_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.ues_id_seq OWNER TO exam_user;

--
-- Name: ues_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: exam_user
--

ALTER SEQUENCE public.ues_id_seq OWNED BY public.ues.id;


--
-- Name: users; Type: TABLE; Schema: public; Owner: exam_user
--

CREATE TABLE public.users (
    id integer NOT NULL,
    email character varying(120) NOT NULL,
    password_hash character varying(255) NOT NULL,
    full_name character varying(100) NOT NULL,
    role public.userrole NOT NULL,
    is_active boolean,
    created_at timestamp without time zone,
    last_login timestamp without time zone
);


ALTER TABLE public.users OWNER TO exam_user;

--
-- Name: users_id_seq; Type: SEQUENCE; Schema: public; Owner: exam_user
--

CREATE SEQUENCE public.users_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.users_id_seq OWNER TO exam_user;

--
-- Name: users_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: exam_user
--

ALTER SEQUENCE public.users_id_seq OWNED BY public.users.id;


--
-- Name: correction_history id; Type: DEFAULT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.correction_history ALTER COLUMN id SET DEFAULT nextval('public.correction_history_id_seq'::regclass);


--
-- Name: ecs id; Type: DEFAULT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.ecs ALTER COLUMN id SET DEFAULT nextval('public.ecs_id_seq'::regclass);


--
-- Name: formations id; Type: DEFAULT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.formations ALTER COLUMN id SET DEFAULT nextval('public.formations_id_seq'::regclass);


--
-- Name: reclamations id; Type: DEFAULT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.reclamations ALTER COLUMN id SET DEFAULT nextval('public.reclamations_id_seq'::regclass);


--
-- Name: semesters id; Type: DEFAULT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.semesters ALTER COLUMN id SET DEFAULT nextval('public.semesters_id_seq'::regclass);


--
-- Name: student_papers id; Type: DEFAULT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.student_papers ALTER COLUMN id SET DEFAULT nextval('public.student_papers_id_seq'::regclass);


--
-- Name: subjects id; Type: DEFAULT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.subjects ALTER COLUMN id SET DEFAULT nextval('public.subjects_id_seq'::regclass);


--
-- Name: ues id; Type: DEFAULT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.ues ALTER COLUMN id SET DEFAULT nextval('public.ues_id_seq'::regclass);


--
-- Name: users id; Type: DEFAULT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.users ALTER COLUMN id SET DEFAULT nextval('public.users_id_seq'::regclass);


--
-- Data for Name: correction_history; Type: TABLE DATA; Schema: public; Owner: exam_user
--

COPY public.correction_history (id, paper_id, corrector_id, old_score, new_score, old_grade, new_grade, reason, created_at) FROM stdin;
1	3	3	11.5	14	=== CORRECTION DÉTAILLÉE ===\n\n**EXERCICE 1: Concepts Fondamentaux (6 points)**\n\n**Question 1.1 (3 points) - Note obtenue: 1,5/3**\nL'étudiant donne une définition correcte mais incomplète de la blockchain comme "registre numérique décentralisé, transparent et sécurisé". Il manque la notion de chaîne de blocs liés cryptographiquement (0,5 pt perdu). Les caractéristiques mentionnées (décentralisation, transparence, sécurité) sont pertinentes mais l'immutabilité n'est pas explicitement citée (0,5 pt perdu). La réponse reste trop succincte pour une question à 3 points.\n\n**Question 1.2 (2 points) - Note obtenue: 1,5/2**\nLa structure du bloc est partiellement décrite avec "transactions, hash précédent, timestamp". L'étudiant montre une compréhension correcte des éléments essentiels, mais la définition d'un bloc en tant qu'unité de stockage n'est pas donnée (0,5 pt perdu). Le nonce n'est pas mentionné.\n\n**Question 1.3 (1 point) - Note obtenue: 0,5/1**\nLa réponse "plusieurs ordinateurs gèrent le réseau" est trop simpliste. L'étudiant comprend l'idée de distribution mais n'explique pas clairement l'absence d'autorité centrale (0,5 pt perdu).\n\n**EXERCICE 2: Mécanismes de Consensus (6 points)**\n\n**Question 2.1 (2 points) - Note obtenue: 1/2**\nLa définition "accord entre les nœuds pour valider" est correcte mais incomplète. L'étudiant ne mentionne pas la nécessité de résoudre le problème des généraux byzantins ou d'assurer la cohérence dans un environnement décentralisé (1 pt perdu).\n\n**Question 2.2 (4 points) - Note obtenue: 2/4**\nPour PoW: "minage avec calculs. Sécurisé mais énergivore" - principe correct (0,5 pt), avantage sécurité mentionné (0,5 pt), inconvénient énergétique cité (0,5 pt), mais pas d'exemple comme Bitcoin (0,5 pt perdu).\nPour PoS: "validation par stake. Moins d'énergie" - principe correct (0,5 pt), avantage énergétique mentionné (0,5 pt), mais manque les inconvénients et exemples (1 pt perdu).\n\n**EXERCICE 3: Smart Contracts et Applications (8 points)**\n\n**Question 3.1 (3 points) - Note obtenue: 2/3**\n"Contrat automatique" est une définition correcte mais simplifiée. Les exemples "paiement auto, assurance" sont pertinents (1,5 pt). Cependant, la définition manque de précision technique sur l'aspect programmable et l'immutabilité (0,5 pt perdu), et l'exécution basée sur des conditions prédéfinies n'est pas explicite (0,5 pt perdu).\n\n**Question 3.2 (3 points) - Note obtenue: 2/3**\nL'étudiant distingue correctement publique/privée avec Bitcoin comme exemple de blockchain publique. "Entreprises (fermé)" pour la blockchain privée est correct mais manque d'un exemple précis comme Hyperledger (0,5 pt perdu). Les caractéristiques (ouvert/fermé) sont mentionnées mais mériteraient plus de développement (0,5 pt perdu).\n\n**Question 3.3 (2 points) - Note obtenue: 1/2**\nTrois domaines sont cités: "Supply chain, santé, identité" mais sans explication de leur utilisation dans chaque cas. L'étudiant montre une connaissance des applications mais ne développe pas comment la blockchain est utilisée concrètement (1 pt perdu).\n\n=== RÉSUMÉ ===\n\n**Points forts:**\n- Compréhension générale correcte des concepts blockchain\n- Connaissance des mécanismes de consensus PoW et PoS\n- Identification pertinente des domaines d'application\n- Distinction claire entre blockchain publique et privée\n\n**Points à améliorer:**\n- Développement insuffisant des réponses pour un examen de 2 heures\n- Manque de précision technique dans les définitions\n- Exemples concrets insuffisamment détaillés\n- Explications trop succinctes ne reflétant pas la profondeur attendue\n- Nécessité d'approfondir les aspects techniques et les enjeux\n\nL'étudiant démontre une compréhension de base solide mais ses réponses manquent de profondeur et de développement pour un examen de ce niveau.\n\nNote totale: 11.50/20	Note modifiée suite à réclamation: 14/20	Réclamation acceptée: Je te donne une nouvelle note.	2025-11-26 17:57:18.509387
\.


--
-- Data for Name: ecs; Type: TABLE DATA; Schema: public; Owner: exam_user
--

COPY public.ecs (id, ue_id, code, name, cm, td, tp, tpe, vht, coefficient, is_active, created_at) FROM stdin;
\.


--
-- Data for Name: formations; Type: TABLE DATA; Schema: public; Owner: exam_user
--

COPY public.formations (id, code, name, level, department, description, is_active, created_at) FROM stdin;
\.


--
-- Data for Name: reclamations; Type: TABLE DATA; Schema: public; Owner: exam_user
--

COPY public.reclamations (id, paper_id, student_id, reason, status, response, responded_by_id, created_at, updated_at) FROM stdin;
1	3	4	Je veux que vous me recorriger la copie	RESOLVED	Je te donne une nouvelle note.	3	2025-11-26 17:56:07.274387	2025-11-26 17:57:18.495434
2	4	5	Bonjour Professeur, la note que vous m'avez attribué ne me correspond pas.   	REJECTED	Désolé, je ne peut satisfaire  ta demande.	3	2025-11-26 18:06:49.037925	2025-11-26 18:09:42.287102
\.


--
-- Data for Name: semesters; Type: TABLE DATA; Schema: public; Owner: exam_user
--

COPY public.semesters (id, formation_id, number, name, total_credits, is_active, created_at) FROM stdin;
\.


--
-- Data for Name: student_papers; Type: TABLE DATA; Schema: public; Owner: exam_user
--

COPY public.student_papers (id, subject_id, student_id, content, grade, score, filename, corrected_by_id, created_at, corrected_at) FROM stdin;
1	1	4	COPIE D'EXAMEN - BLOCKCHAIN  \nNom: GUEYE\nPrénom: Abdou \nEXERCICE 1: \n1.1) Blockchain: registre numérique décentralisé, transparent et sécurisé  \n1.2) Bloc: contient transactions, hash précédent, timestamp  \n1.3) Décentralisation: plusieurs ordinateurs gèrent le réseau  \nEXERCICE 2: 2.1) Consensus: accord entre les nœuds pour valider\n2.2) PoW: minage avec calculs. Sécurisé mais énergivore. PoS: validation par stake. Moins \nd'énergie.\n EXERCICE 3: \n3.1) Smart contract: contrat automatique. Ex: paiement auto, assurance  \n3.2) Publique: Bitcoin (ouvert). Privée: entreprises (fermé)  \n3.3) Supply chain, santé, identité	=== CORRECTION DÉTAILLÉE ===\n\n**EXERCICE 1: Concepts Fondamentaux (6 points)**\n\n**Question 1.1 (3 points) - Note obtenue: 1,5/3**\n- Définition de la blockchain: 0,5/1 point\n  * "Registre numérique décentralisé" est correct mais incomplet (manque la notion de chaîne de blocs liés cryptographiquement)\n- Caractéristiques principales: 1/2 points\n  * Décentralisation mentionnée (0,5 pt)\n  * Transparence et sécurité évoquées (0,5 pt)\n  * Manque: immutabilité et sécurité cryptographique détaillées\n\n**Question 1.2 (2 points) - Note obtenue: 1/2**\n- Définition d'un bloc: 0/0,5 point (non défini clairement)\n- Structure du bloc: 1/1,5 point\n  * Hash précédent mentionné (0,5 pt)\n  * Transactions mentionnées (0,5 pt)\n  * Timestamp mentionné (0 pt car pas de nonce ni hash du bloc)\n\n**Question 1.3 (1 point) - Note obtenue: 0,5/1**\n- Concept de décentralisation: 0,5/1 point\n  * "Plusieurs ordinateurs gèrent le réseau" est une approche correcte mais simpliste\n  * Manque la notion d'absence d'autorité centrale\n\n**EXERCICE 2: Mécanismes de Consensus (6 points)**\n\n**Question 2.1 (2 points) - Note obtenue: 1/2**\n- Définition mécanisme de consensus: 0,5/1 point\n  * "Accord entre les nœuds pour valider" est correct mais très succinct\n- Nécessité: 0,5/1 point\n  * Réponse trop brève, manque l'explication du problème des généraux byzantins\n\n**Question 2.2 (4 points) - Note obtenue: 2/4**\n- Proof of Work (PoW): 1/2 points\n  * Principe mentionné ("minage avec calculs") (0,5 pt)\n  * Avantage (sécurisé) et inconvénient (énergivore) mentionnés (0,5 pt)\n  * Manque un exemple concret\n- Proof of Stake (PoS): 1/2 points\n  * Principe évoqué ("validation par stake") (0,5 pt)\n  * Avantage énergétique mentionné (0,5 pt)\n  * Manque les inconvénients et exemples\n\n**EXERCICE 3: Smart Contracts et Applications (8 points)**\n\n**Question 3.1 (3 points) - Note obtenue: 2/3**\n- Définition smart contract: 1/1,5 point\n  * "Contrat automatique" est correct mais très simplifié\n  * Manque les aspects techniques (programme sur blockchain, immutabilité)\n- Exemples d'utilisation: 1/1,5 point\n  * "Paiement auto" et "assurance" sont pertinents (1 pt)\n  * Manque de précision dans l'explication\n\n**Question 3.2 (3 points) - Note obtenue: 1,5/3**\n- Blockchain publique: 1/1,5 point\n  * Exemple Bitcoin correct (0,5 pt)\n  * Caractéristique "ouvert" mentionnée (0,5 pt)\n  * Manque définition précise\n- Blockchain privée: 0,5/1,5 point\n  * "Entreprises (fermé)" est une approche correcte mais très succincte\n  * Manque exemple concret et définition précise\n\n**Question 3.3 (2 points) - Note obtenue: 1/2**\n- Trois domaines mentionnés: 1/2 points\n  * Supply chain, santé, identité sont corrects (1 pt)\n  * Manque complètement les explications sur l'utilisation dans chaque domaine\n\n=== RÉSUMÉ ===\n\n**Note totale: 8,5/20**\n\n**Répartition par exercice:**\n- Exercice 1: 3/6 points\n- Exercice 2: 3/6 points  \n- Exercice 3: 2,5/8 points\n\n**Appréciation:** \nCopie révélant une connaissance superficielle des concepts blockchain. L'étudiant démontre une compréhension basique des notions principales mais manque de précision technique et de développement dans ses réponses. Les définitions sont souvent trop succinctes et manquent de rigueur scientifique. Il est nécessaire d'approfondir les connaissances théoriques et de travailler sur la capacité à expliquer les concepts de manière détaillée et structurée. Des efforts particuliers sont à fournir sur les mécanismes de consensus et les applications pratiques de la blockchain.\n\n**Points à améliorer:**\n- Précision du vocabulaire technique\n- Développement des explications\n- Ajout d'exemples concrets\n- Structure des réponses	0	paper_20251126_174249_copie_blockchain_abdou_gueye.pdf	3	2025-11-26 17:43:11.065168	2025-11-26 17:43:11.057255
2	1	5	COPIE D'EXAMEN - BLOCKCHAIN \nNom: SECK \nPrénom: Marième \nEXERCICE 1: \n1.1) Blockchain = base de données distribuée qui stocke les transactions.\nCaractéristiques: \n- Décentralisée (pas de serveur central)\n- Transparente (tout le monde peut voir)\n- Immuable (impossible de modifier)\n- Sécurisée (cryptographie)\n1.2) Un bloc contient:\n- Hash du bloc précédent\n- Les transactions\n- Un timestamp\n- Son propre hash Tous les blocs sont liés entre eux formant une chaîne.\n1.3) Décentralisation = le réseau est géré par plusieurs ordinateurs (nœuds) au lieu d'un seul serveur \ncentral.\nEXERCICE 2: \n2.1) Mécanisme de consensus: permet à tous les nœuds de se mettre d'accord sur les transactions \nvalides. Nécessaire car il n'y a pas d'autorité centrale pour valider.\n2.2) PoW:\nLes mineurs résolvent des calculs difficiles \n- Avantages: sécurisé\n- Inconvénients: consomme beaucoup d'énergie\nPoS: On choisit les validateurs selon leur mise \n- Avantages: moins d'énergie\n- Inconvénients: favorise les riches\nEXERCICE 3: \n3.1) Smart contract: programme qui s'exécute automatiquement. Exemples: vente automatique de \nmaison, distribution automatique de royalties\n3.2) Publique: tout le monde peut participer (Bitcoin) Privée: seulement les membres autorisés \n(entreprises)\n3.3)\n - Supply chain: suivre les produits\n- Santé: partager dossiers médicaux\n- V ote électronique: votes sécurisés et transparents	=== CORRECTION DÉTAILLÉE ===\n\n**EXERCICE 1: Concepts Fondamentaux (6 points)**\n\n**Question 1.1 (3 points) - Note obtenue: 2,5/3**\n✓ Définition correcte de la blockchain comme base de données distribuée (0,5/0,5)\n✓ Chaînage des blocs mentionné implicitement (0,5/0,5)\n✓ Décentralisation bien expliquée (0,5/0,5)\n✓ Transparence correctement identifiée (0,5/0,5)\n✓ Immutabilité bien comprise (0,5/0,5)\n✓ Sécurité cryptographique mentionnée (0,5/0,5)\n✗ Manque de précision sur le terme "registre décentralisé" (-0,5)\n\n**Question 1.2 (2 points) - Note obtenue: 2/2**\n✓ Structure du bloc bien détaillée (1,5/1,5)\n✓ Hash du bloc précédent mentionné (inclus)\n✓ Transactions incluses (inclus)\n✓ Timestamp présent (inclus)\n✓ Hash propre du bloc mentionné (inclus)\n✓ Concept de chaînage expliqué (0,5/0,5)\n\n**Question 1.3 (1 point) - Note obtenue: 1/1**\n✓ Décentralisation bien définie (0,5/0,5)\n✓ Distribution sur plusieurs nœuds expliquée (0,5/0,5)\n\n**EXERCICE 2: Mécanismes de Consensus (6 points)**\n\n**Question 2.1 (2 points) - Note obtenue: 1,5/2**\n✓ Définition du mécanisme de consensus correcte (1/1)\n✓ Nécessité partiellement expliquée (0,5/1)\n✗ Manque la référence au problème des généraux byzantins (-0,5)\n\n**Question 2.2 (4 points) - Note obtenue: 2,5/4**\n**PoW (2 points) - 1,5/2:**\n✓ Principe de fonctionnement correct (0,5/0,5)\n✓ Avantage sécurité mentionné (0,5/0,5)\n✓ Inconvénient énergétique identifié (0,5/0,5)\n✗ Manque d'exemple concret (Bitcoin) (-0,5)\n\n**PoS (2 points) - 1/2:**\n✓ Principe basé sur la mise/détention (0,5/0,5)\n✓ Avantage énergétique mentionné (0,5/0,5)\n✗ Inconvénient trop simplifié ("favorise les riches") (-0,5)\n✗ Manque d'exemple (Ethereum 2.0) (-0,5)\n\n**EXERCICE 3: Smart Contracts et Applications (8 points)**\n\n**Question 3.1 (3 points) - Note obtenue: 2,5/3**\n✓ Définition du smart contract correcte (1/1,5)\n✓ Auto-exécution mentionnée (inclus)\n✗ Manque les aspects d'immutabilité et conditions prédéfinies (-0,5)\n✓ Deux exemples pertinents fournis (1,5/1,5)\n\n**Question 3.2 (3 points) - Note obtenue: 2/3**\n✓ Blockchain publique bien définie (1/1,5)\n✓ Exemple Bitcoin correct (inclus)\n✗ Manque de détails sur la transparence totale (-0,5)\n✓ Blockchain privée correctement expliquée (1/1,5)\n✗ Manque d'exemple précis (Hyperledger, Corda) (-0,5)\n\n**Question 3.3 (2 points) - Note obtenue: 2/2**\n✓ Supply chain avec explication (0,67/0,67)\n✓ Santé avec application pertinente (0,67/0,67)\n✓ Vote électronique bien expliqué (0,66/0,66)\n\n=== RÉSUMÉ ===\n\n**Note totale: 13,5/20**\n\n**Répartition par exercice:**\n- Exercice 1: 5,5/6 points\n- Exercice 2: 4/6 points  \n- Exercice 3: 4/8 points\n\n**Appréciation:** \nCopie correcte montrant une bonne compréhension des concepts fondamentaux de la blockchain. Les définitions sont généralement justes et les explications claires. Points forts: structure des blocs bien maîtrisée, applications pratiques bien identifiées. Points à améliorer: manque de précision technique sur certains concepts (problème des généraux byzantins, exemples concrets pour PoW/PoS), et approfondissement nécessaire sur les mécanismes de consensus. Le niveau de détail pourrait être renforcé pour atteindre l'excellence.\n\n**Mention:** Assez Bien	0	paper_20251126_174517_copie_blockchain_cheikh_fall.pdf	3	2025-11-26 17:45:38.880964	2025-11-26 17:45:38.867936
3	1	4	COPIE D'EXAMEN - BLOCKCHAIN  \nNom: GUEYE\nPrénom: Abdou \nEXERCICE 1: \n1.1) Blockchain: registre numérique décentralisé, transparent et sécurisé  \n1.2) Bloc: contient transactions, hash précédent, timestamp  \n1.3) Décentralisation: plusieurs ordinateurs gèrent le réseau  \nEXERCICE 2: 2.1) Consensus: accord entre les nœuds pour valider\n2.2) PoW: minage avec calculs. Sécurisé mais énergivore. PoS: validation par stake. Moins \nd'énergie.\n EXERCICE 3: \n3.1) Smart contract: contrat automatique. Ex: paiement auto, assurance  \n3.2) Publique: Bitcoin (ouvert). Privée: entreprises (fermé)  \n3.3) Supply chain, santé, identité	=== CORRECTION DÉTAILLÉE ===\n\n**EXERCICE 1: Concepts Fondamentaux (6 points)**\n\n**Question 1.1 (3 points) - Note obtenue: 1,5/3**\nL'étudiant donne une définition correcte mais incomplète de la blockchain comme "registre numérique décentralisé, transparent et sécurisé". Il manque la notion de chaîne de blocs liés cryptographiquement (0,5 pt perdu). Les caractéristiques mentionnées (décentralisation, transparence, sécurité) sont pertinentes mais l'immutabilité n'est pas explicitement citée (0,5 pt perdu). La réponse reste trop succincte pour une question à 3 points.\n\n**Question 1.2 (2 points) - Note obtenue: 1,5/2**\nLa structure du bloc est partiellement décrite avec "transactions, hash précédent, timestamp". L'étudiant montre une compréhension correcte des éléments essentiels, mais la définition d'un bloc en tant qu'unité de stockage n'est pas donnée (0,5 pt perdu). Le nonce n'est pas mentionné.\n\n**Question 1.3 (1 point) - Note obtenue: 0,5/1**\nLa réponse "plusieurs ordinateurs gèrent le réseau" est trop simpliste. L'étudiant comprend l'idée de distribution mais n'explique pas clairement l'absence d'autorité centrale (0,5 pt perdu).\n\n**EXERCICE 2: Mécanismes de Consensus (6 points)**\n\n**Question 2.1 (2 points) - Note obtenue: 1/2**\nLa définition "accord entre les nœuds pour valider" est correcte mais incomplète. L'étudiant ne mentionne pas la nécessité de résoudre le problème des généraux byzantins ou d'assurer la cohérence dans un environnement décentralisé (1 pt perdu).\n\n**Question 2.2 (4 points) - Note obtenue: 2/4**\nPour PoW: "minage avec calculs. Sécurisé mais énergivore" - principe correct (0,5 pt), avantage sécurité mentionné (0,5 pt), inconvénient énergétique cité (0,5 pt), mais pas d'exemple comme Bitcoin (0,5 pt perdu).\nPour PoS: "validation par stake. Moins d'énergie" - principe correct (0,5 pt), avantage énergétique mentionné (0,5 pt), mais manque les inconvénients et exemples (1 pt perdu).\n\n**EXERCICE 3: Smart Contracts et Applications (8 points)**\n\n**Question 3.1 (3 points) - Note obtenue: 2/3**\n"Contrat automatique" est une définition correcte mais simplifiée. Les exemples "paiement auto, assurance" sont pertinents (1,5 pt). Cependant, la définition manque de précision technique sur l'aspect programmable et l'immutabilité (0,5 pt perdu), et l'exécution basée sur des conditions prédéfinies n'est pas explicite (0,5 pt perdu).\n\n**Question 3.2 (3 points) - Note obtenue: 2/3**\nL'étudiant distingue correctement publique/privée avec Bitcoin comme exemple de blockchain publique. "Entreprises (fermé)" pour la blockchain privée est correct mais manque d'un exemple précis comme Hyperledger (0,5 pt perdu). Les caractéristiques (ouvert/fermé) sont mentionnées mais mériteraient plus de développement (0,5 pt perdu).\n\n**Question 3.3 (2 points) - Note obtenue: 1/2**\nTrois domaines sont cités: "Supply chain, santé, identité" mais sans explication de leur utilisation dans chaque cas. L'étudiant montre une connaissance des applications mais ne développe pas comment la blockchain est utilisée concrètement (1 pt perdu).\n\n=== RÉSUMÉ ===\n\n**Points forts:**\n- Compréhension générale correcte des concepts blockchain\n- Connaissance des mécanismes de consensus PoW et PoS\n- Identification pertinente des domaines d'application\n- Distinction claire entre blockchain publique et privée\n\n**Points à améliorer:**\n- Développement insuffisant des réponses pour un examen de 2 heures\n- Manque de précision technique dans les définitions\n- Exemples concrets insuffisamment détaillés\n- Explications trop succinctes ne reflétant pas la profondeur attendue\n- Nécessité d'approfondir les aspects techniques et les enjeux\n\nL'étudiant démontre une compréhension de base solide mais ses réponses manquent de profondeur et de développement pour un examen de ce niveau.\n\nNote totale: 11.50/20	14	paper_20251126_175356_copie_blockchain_abdou_gueye.pdf	3	2025-11-26 17:54:17.771418	2025-11-26 17:57:18.507433
4	1	5	COPIE D'EXAMEN - BLOCKCHAIN \nNom: SECK \nPrénom: Marième \nEXERCICE 1: \n1.1) Blockchain = base de données distribuée qui stocke les transactions.\nCaractéristiques: \n- Décentralisée (pas de serveur central)\n- Transparente (tout le monde peut voir)\n- Immuable (impossible de modifier)\n- Sécurisée (cryptographie)\n1.2) Un bloc contient:\n- Hash du bloc précédent\n- Les transactions\n- Un timestamp\n- Son propre hash Tous les blocs sont liés entre eux formant une chaîne.\n1.3) Décentralisation = le réseau est géré par plusieurs ordinateurs (nœuds) au lieu d'un seul serveur \ncentral.\nEXERCICE 2: \n2.1) Mécanisme de consensus: permet à tous les nœuds de se mettre d'accord sur les transactions \nvalides. Nécessaire car il n'y a pas d'autorité centrale pour valider.\n2.2) PoW:\nLes mineurs résolvent des calculs difficiles \n- Avantages: sécurisé\n- Inconvénients: consomme beaucoup d'énergie\nPoS: On choisit les validateurs selon leur mise \n- Avantages: moins d'énergie\n- Inconvénients: favorise les riches\nEXERCICE 3: \n3.1) Smart contract: programme qui s'exécute automatiquement. Exemples: vente automatique de \nmaison, distribution automatique de royalties\n3.2) Publique: tout le monde peut participer (Bitcoin) Privée: seulement les membres autorisés \n(entreprises)\n3.3)\n - Supply chain: suivre les produits\n- Santé: partager dossiers médicaux\n- V ote électronique: votes sécurisés et transparents	=== CORRECTION DÉTAILLÉE ===\n\n**EXERCICE 1: Concepts Fondamentaux (6 points)**\n\n**Question 1.1 (3 points) - Note obtenue: 2,5/3**\n- Définition de la blockchain: 1/1 point\n  ✓ "Base de données distribuée qui stocke les transactions" - définition correcte et claire\n- Caractéristiques principales: 1,5/2 points\n  ✓ Décentralisation bien expliquée (0,5/0,5)\n  ✓ Transparence mentionnée (0,5/0,5)\n  ✓ Immutabilité correctement identifiée (0,5/0,5)\n  ✗ Sécurité cryptographique mentionnée mais sans développement (0/0,5)\n\n**Question 1.2 (2 points) - Note obtenue: 1,5/2**\n- Définition d'un bloc: 0,5/0,5 point\n  ✓ Implicitement comprise dans la structure décrite\n- Structure du bloc: 1/1,5 point\n  ✓ Hash du bloc précédent (0,5/0,5)\n  ✓ Transactions mentionnées (0,5/0,5)\n  ✓ Timestamp présent (0,25/0,5)\n  ✗ Hash propre mentionné mais nonce absent (0,25/0,5)\n\n**Question 1.3 (1 point) - Note obtenue: 1/1**\n✓ Concept bien expliqué avec la notion de nœuds multiples vs serveur central\n\n**EXERCICE 2: Mécanismes de Consensus (6 points)**\n\n**Question 2.1 (2 points) - Note obtenue: 1,5/2**\n- Définition: 0,5/1 point\n  ✓ Idée d'accord entre nœuds présente mais définition incomplète\n- Nécessité: 1/1 point\n  ✓ Absence d'autorité centrale bien identifiée (0,5/0,5)\n  ✓ Besoin de validation collective compris (0,5/0,5)\n\n**Question 2.2 (4 points) - Note obtenue: 2,5/4**\n- Proof of Work: 1,5/2 points\n  ✓ Principe correct (calculs difficiles) (0,5/0,5)\n  ✓ Avantage sécurité mentionné (0,5/0,5)\n  ✓ Inconvénient énergétique identifié (0,5/0,5)\n  ✗ Pas d'exemple concret (0/0,5)\n- Proof of Stake: 1/2 points\n  ✓ Principe basé sur la mise compris (0,5/0,5)\n  ✓ Avantage énergétique mentionné (0,5/0,5)\n  ✗ Inconvénient "favorise les riches" trop simpliste (0/0,5)\n  ✗ Pas d'exemple (0/0,5)\n\n**EXERCICE 3: Smart Contracts et Applications (8 points)**\n\n**Question 3.1 (3 points) - Note obtenue: 2,5/3**\n- Définition: 1/1,5 point\n  ✓ Auto-exécution mentionnée (0,5/0,5)\n  ✗ Conditions prédéfinies non explicites (0/0,5)\n  ✗ Immutabilité non mentionnée (0/0,5)\n  ✓ Bonus pour "programme" (0,5)\n- Exemples: 1,5/1,5 point\n  ✓ Vente automatique de maison (0,75/0,75)\n  ✓ Distribution de royalties (0,75/0,75)\n\n**Question 3.2 (3 points) - Note obtenue: 2/3**\n- Blockchain publique: 1/1,5 point\n  ✓ Participation ouverte comprise (0,5/0,5)\n  ✓ Exemple Bitcoin correct (0,5/0,5)\n  ✗ Transparence non explicitement mentionnée (0/0,5)\n- Blockchain privée: 1/1,5 point\n  ✓ Accès restreint compris (0,5/0,5)\n  ✓ Contexte entreprise approprié (0,5/0,5)\n  ✗ Pas d'exemple technique précis (0/0,5)\n\n**Question 3.3 (2 points) - Note obtenue: 2/2**\n✓ Supply chain avec traçabilité (0,67/0,67)\n✓ Santé avec partage de dossiers (0,67/0,67)\n✓ Vote électronique avec sécurité et transparence (0,66/0,66)\n\n=== RÉSUMÉ ===\n\n**Points forts:**\n- Bonne compréhension globale des concepts blockchain\n- Définitions claires et accessibles\n- Exemples d'applications pertinents et variés\n- Structure de réponse logique et organisée\n- Maîtrise du vocabulaire technique de base\n\n**Points à améliorer:**\n- Développement insuffisant de certains concepts (sécurité cryptographique, immutabilité des smart contracts)\n- Manque d'exemples concrets pour PoW/PoS (Bitcoin, Ethereum)\n- Explication trop superficielle des inconvénients du PoS\n- Structure des blocs incomplète (nonce manquant)\n- Définitions parfois trop simplifiées\n\n**Appréciation générale:**\nCopie correcte montrant une compréhension satisfaisante des concepts fondamentaux de la blockchain. L'étudiant maîtrise les bases mais manque de précision technique sur certains points. Les applications pratiques sont bien comprises.\n\nNote totale: 13.00/20	13	paper_20251126_180133_copie_blockchain_cheikh_fall.pdf	3	2025-11-26 18:01:59.099136	2025-11-26 18:01:59.084416
5	2	8	COPIE D'EXAMEN - CYBERSÉCURITÉ \nNom: DIOP \nPrénom: Aminata \nEXERCICE 1: \n1.1) CIA:\n- Confidentialité: protéger les données\n- Intégrité: pas de modification\n- Disponibilité: toujours accessible\n1.2) Vulnérabilité: faille, Menace: danger, Risque: probabilité d'attaque\nEXERCICE 2: \n2.1) Symétrique: une seule clé (AES) Asymétrique: deux clés (RSA)\n2.2) Hachage: code unique pour les données. SHA-256, MD5 2.3) SSL/TLS sécurise les sites web \navec HTTPS EXERCICE\n3: 3.1) a) Phishing: faux emails \nb) MITM: écouter entre deux personnes \nc) SQL Injection: pirater base de données\nd) DDoS: bloquer un site avec trop de connexions\n3.2) Protection mots de passe:\n- Bloquer après 3 essais\n- Mot de passe fort - Double authentification\n3.3) Pare-feu bloque les attaques.\nTypes: réseau et application	=== CORRECTION DÉTAILLÉE ===\n\n**EXERCICE 1: Concepts Fondamentaux (5 points)**\n\nQuestion 1.1 (3 points) - **2,5/3 points**\n- Confidentialité: "protéger les données" - définition trop simpliste mais l'idée est présente (0,8/1)\n- Intégrité: "pas de modification" - correct mais très succinct (0,9/1)\n- Disponibilité: "toujours accessible" - correct dans l'idée (0,8/1)\n\nQuestion 1.2 (2 points) - **1,5/2 points**\n- Vulnérabilité: "faille" - correct mais incomplet (0,5/0,7)\n- Menace: "danger" - correct mais très succinct (0,5/0,7)\n- Risque: "probabilité d'attaque" - partiellement correct, manque la notion de conséquences (0,5/0,6)\n\n**EXERCICE 2: Cryptographie (6 points)**\n\nQuestion 2.1 (3 points) - **2,5/3 points**\n- Chiffrement symétrique: "une seule clé" - correct mais incomplet, manque la précision sur l'usage (0,7/1)\n- Exemple symétrique: AES - correct (0,5/0,5)\n- Chiffrement asymétrique: "deux clés" - correct mais manque la précision publique/privée (0,8/1)\n- Exemple asymétrique: RSA - correct (0,5/0,5)\n\nQuestion 2.2 (2 points) - **1,5/2 points**\n- Définition fonction de hachage: "code unique pour les données" - idée correcte mais imprécise, manque la notion de taille fixe (0,5/1)\n- Deux algorithmes: SHA-256, MD5 - correct (1/1)\n\nQuestion 2.3 (1 point) - **0,3/1 point**\n- "SSL/TLS sécurise les sites web avec HTTPS" - très superficiel, manque l'explication du fonctionnement (authentification, établissement du canal sécurisé)\n\n**EXERCICE 3: Attaques et Défenses (9 points)**\n\nQuestion 3.1 (4 points) - **3,2/4 points**\n- Phishing: "faux emails" - correct mais incomplet, manque l'objectif (vol d'informations) (0,7/1)\n- MITM: "écouter entre deux personnes" - correct dans l'idée mais manque la notion d'interception active (0,8/1)\n- SQL Injection: "pirater base de données" - correct dans l'idée mais manque la technique d'injection de code (0,7/1)\n- DDoS: "bloquer un site avec trop de connexions" - correct et bien expliqué (1/1)\n\nQuestion 3.2 (3 points) - **2,8/3 points**\n- "Bloquer après 3 essais" - correct, limitation des tentatives (1/1)\n- "Mot de passe fort" - correct, politique de complexité (0,9/1)\n- "Double authentification" - correct, 2FA/MFA (0,9/1)\n\nQuestion 3.3 (2 points) - **1,2/2 points**\n- Définition pare-feu: "bloque les attaques" - trop simpliste, manque la notion de contrôle du trafic selon des règles (0,4/1)\n- Deux types: "réseau et application" - partiellement correct, "réseau" est bon mais "application" n'est pas un type standard de pare-feu (0,8/1)\n\n=== RÉSUMÉ ===\n\n**Points forts:**\n- Bonne connaissance générale des concepts de base\n- Exemples d'algorithmes cryptographiques corrects (AES, RSA, SHA-256, MD5)\n- Mesures de protection contre les attaques par force brute bien identifiées\n- Compréhension correcte des principales attaques (phishing, MITM, SQL injection, DDoS)\n\n**Points à améliorer:**\n- Définitions trop succinctes et manquant de précision technique\n- Explication du fonctionnement SSL/TLS insuffisante\n- Définition du pare-feu trop simpliste\n- Manque de détails dans les explications des concepts fondamentaux\n- Types de pare-feu mal identifiés\n\nNote totale: 15.50/20	15.5	paper_20251126_183414_copie_cybersecurite_aminata_diop.pdf	6	2025-11-26 18:34:32.668036	2025-11-26 18:34:32.661692
6	2	9	COPIE D'EXAMEN - CYBERSÉCURITÉ \nNom: SOW \nPrénom: Fatou \nEXERCICE 1: \n1.1) Les trois piliers de la sécurité (CIA):\n- Confidentialité: Garantir que seules les personnes autorisées accèdent aux informations. Protection\ncontre les accès non autorisés. \n- Intégrité: Assurer que les données ne sont pas modifiées de manière non autorisée. Les \ninformations restent exactes et complètes.\n- Disponibilité: S'assurer que les systèmes et données sont accessibles quand nécessaire aux \nutilisateurs légitimes.\n1.2) - Vulnérabilité: Faiblesse dans un système qui peut être exploitée (ex: logiciel non mis à jour)\n- Menace: Danger potentiel qui pourrait exploiter une vulnérabilité (ex: hacker, malware)\n- Risque: Probabilité qu'une menace exploite une vulnérabilité et cause des dommages EXERCICE \n2: 2.1) Chiffrement symétrique:\nUtilise la même clé pour chiffrer et déchiffrer. Rapide mais problème de distribution de clés. \nExemple: AES (Advanced Encryption Standard). \nChiffrement asymétrique: Utilise une paire de clés (publique/privée). \nPlus lent mais résout le problème de distribution. \nExemple: RSA. \n2.2) Une fonction de hachage transforme des données de taille variable en une empreinte de taille \nfixe. C'est une fonction à sens unique (impossible de retrouver les données d'origine). Algorithmes: \nSHA-256, MD5 (obsolète mais encore utilisé).\n2.3) Les certificats SSL/TLS permettent l'authentification des sites web et le chiffrement des \ncommunications. Une autorité de certification (CA) vérifie l'identité du propriétaire et signe le \ncertificat. Le navigateur vérifie la signature et établit une connexion chiffrée.\nEXERCICE 3: \n3.1) Types d'attaques:\na) Phishing: Technique d'ingénierie sociale où l'attaquant se fait passer pour une entité légitime \n(email, site) pour voler des informations sensibles (identifiants, données bancaires). \nb) Man-in-the-Middle: L'attaquant s'interpose dans la communication entre deux parties pour \nintercepter, modifier ou voler des données sans que les victimes le sachent. \nc) SQL Injection: Injection de code SQL malveillant dans les champs de saisie d'une application \nweb pour manipuler la base de données (accès, modification, suppression de données).\nd) DDoS: Attaque visant à rendre un service indisponible en le submergeant de requêtes provenant \nde multiples sources (botnet), saturant ainsi les ressources.\n3.2) Mesures contre les attaques par force brute:\n- Limiter le nombre de tentatives de connexion (par exemple 3 essais avant blocage temporaire)\n- Implémenter un délai croissant entre les tentatives échouées\n- Utiliser l'authentification multi-facteurs (2FA/MFA)\n3.3) Un pare-feu est un dispositif de sécurité qui filtre le trafic réseau selon des règles définies, \nbloquant les connexions non autorisées. Types:\n- Pare-feu réseau (filtrage par paquets, analyse au niveau IP)\n- Pare-feu applicatif/WAF (analyse au niveau application, protection web)	=== CORRECTION DÉTAILLÉE ===\n\n**EXERCICE 1: Concepts Fondamentaux (5 points)**\n\nQuestion 1.1 (3 points): **3/3**\n- Confidentialité: 1/1 - Définition parfaite avec mention de la protection contre les accès non autorisés\n- Intégrité: 1/1 - Définition complète et précise sur la non-modification des données\n- Disponibilité: 1/1 - Définition correcte avec mention de l'accessibilité aux utilisateurs légitimes\n\nQuestion 1.2 (2 points): **2/2**\n- Vulnérabilité: 0,7/0,7 - Définition correcte avec exemple pertinent\n- Menace: 0,7/0,7 - Définition précise avec exemples appropriés\n- Risque: 0,6/0,6 - Définition complète incluant la notion de probabilité et de conséquences\n\n**EXERCICE 2: Cryptographie (6 points)**\n\nQuestion 2.1 (3 points): **3/3**\n- Chiffrement symétrique: 1/1 - Définition correcte avec mention du problème de distribution\n- Exemple symétrique: 0,5/0,5 - AES est un excellent exemple\n- Chiffrement asymétrique: 1/1 - Définition parfaite avec paire de clés\n- Exemple asymétrique: 0,5/0,5 - RSA est l'exemple de référence\n\nQuestion 2.2 (2 points): **2/2**\n- Définition fonction de hachage: 1/1 - Définition complète avec mention du caractère à sens unique\n- Deux algorithmes: 1/1 - SHA-256 et MD5 avec note pertinente sur l'obsolescence de MD5\n\nQuestion 2.3 (1 point): **1/1**\n- Fonctionnement SSL/TLS: 1/1 - Explication complète incluant CA, authentification et chiffrement\n\n**EXERCICE 3: Attaques et Défenses (9 points)**\n\nQuestion 3.1 (4 points): **4/4**\n- Phishing: 1/1 - Définition précise avec mention de l'ingénierie sociale et exemples\n- MITM: 1/1 - Explication claire de l'interposition et des actions possibles\n- SQL Injection: 1/1 - Définition correcte avec mention des conséquences\n- DDoS: 1/1 - Explication complète avec mention du botnet et de la saturation\n\nQuestion 3.2 (3 points): **3/3**\n- Mesure 1: 1/1 - Limitation des tentatives avec blocage temporaire\n- Mesure 2: 1/1 - Délais croissants, mesure très pertinente\n- Mesure 3: 1/1 - Authentification multi-facteurs, mesure essentielle\n\nQuestion 3.3 (2 points): **1,5/2**\n- Définition pare-feu: 1/1 - Définition correcte et complète\n- Deux types: 0,5/1 - Pare-feu réseau correct, mais "pare-feu applicatif/WAF" est plus spécialisé que "pare-feu logiciel/personnel" attendu\n\n=== RÉSUMÉ ===\n\n**Points forts:**\n- Maîtrise excellente des concepts fondamentaux de la cybersécurité\n- Définitions précises et complètes avec exemples pertinents\n- Bonne compréhension de la cryptographie (symétrique/asymétrique, hachage, SSL/TLS)\n- Connaissance approfondie des types d'attaques avec explications détaillées\n- Mesures de protection contre la force brute bien identifiées et pertinentes\n- Expression claire et structurée\n- Utilisation appropriée de la terminologie technique\n\n**Points à améliorer:**\n- Distinction entre pare-feu applicatif/WAF et pare-feu logiciel personnel (nuance mineure)\n- Aucun point majeur à améliorer, copie de très haute qualité\n\nCette copie démontre une excellente maîtrise des concepts de cybersécurité avec des réponses complètes, précises et bien structurées. L'étudiant montre une compréhension approfondie des sujets abordés.\n\nNote totale: 19.50/20	19.5	paper_20251126_183851_copie_cybersecurite_fatou_sow.pdf	6	2025-11-26 18:39:10.011399	2025-11-26 18:39:10.002492
7	2	11	COPIE D'EXAMEN - CYBERSÉCURITÉ \nNom: BA \nPrénom: Ousmane \nEXERCICE 1: \n1.1) CIA Triad:\n- Confidentialité: Les données sont accessibles uniquement aux personnes autorisées\n- Intégrité: Les données ne peuvent pas être modifiées sans autorisation\n- Disponibilité: Les systèmes sont toujours accessibles quand on en a besoin\n1.2) Vulnérabilité = faille dans le système Menace = attaquant ou danger Risque = possibilité que la \nmenace exploite la vulnérabilité\nEXERCICE 2: \n2.1) Symétrique: même clé pour chiffrer et déchiffrer (exemple:\nAES) Asymétrique: \ndeux clés différentes, publique et privée (exemple: RSA) Le symétrique est plus rapide, \nl'asymétrique est plus sûr pour échanger les clés. \n2.2) Fonction de hachage: transforme les données en empreinte unique de taille fixe. On ne peut pas\nrevenir en arrière.\nAlgorithmes: SHA-256, MD5. 2.3) SSL/TLS chiffre les communications web. Le certificat prouve \nl'identité du site et permet d'établir une connexion sécurisée (HTTPS). \nEXERCICE 3: \n3.1) a) Phishing: faux emails qui ressemblent à des vrais pour voler les mots de passe\nb) MITM: l'attaquant se place entre deux personnes pour écouter la communication \nc) SQL Injection: injecter du code SQL dans un formulaire pour pirater la base de données\nd) DDoS: saturer un serveur avec beaucoup de requêtes pour le faire planter\n3.2) Protection contre force brute:\n- Bloquer après plusieurs tentatives ratées\n- Utiliser des mots de passe complexes\n- Ajouter un captcha ou une vérification 2FA 3.3) Pare-feu: bloque les connexions dangereuses \nselon des règles. Types: pare-feu réseau et pare-feu applicatif	=== CORRECTION DÉTAILLÉE ===\n\n**EXERCICE 1: Concepts Fondamentaux (5 points)**\n\nQuestion 1.1 (3 points) - **3/3 points**\n- Confidentialité: 1/1 point - Définition correcte et précise\n- Intégrité: 1/1 point - Définition exacte\n- Disponibilité: 1/1 point - Définition appropriée\nExcellente maîtrise des concepts fondamentaux.\n\nQuestion 1.2 (2 points) - **2/2 points**\n- Vulnérabilité: 0,7/0,7 point - Définition concise mais correcte\n- Menace: 0,7/0,7 point - Bien identifiée comme danger/attaquant\n- Risque: 0,6/0,6 point - Relation correcte entre menace et vulnérabilité\nRéponse synthétique mais complète.\n\n**EXERCICE 2: Cryptographie (6 points)**\n\nQuestion 2.1 (3 points) - **3/3 points**\n- Chiffrement symétrique: 1/1 point - Définition correcte\n- Exemple symétrique: 0,5/0,5 point - AES est un excellent exemple\n- Chiffrement asymétrique: 1/1 point - Concept des deux clés bien expliqué\n- Exemple asymétrique: 0,5/0,5 point - RSA parfaitement approprié\nBonus apprécié sur la comparaison vitesse/sécurité.\n\nQuestion 2.2 (2 points) - **2/2 points**\n- Définition fonction de hachage: 1/1 point - Définition complète avec mention de l'irréversibilité\n- Deux algorithmes: 1/1 point - SHA-256 et MD5 sont corrects\nTrès bonne compréhension du concept.\n\nQuestion 2.3 (1 point) - **1/1 point**\n- Fonctionnement SSL/TLS: 1/1 point - Explication claire couvrant authentification et chiffrement\nMention pertinente du HTTPS.\n\n**EXERCICE 3: Attaques et Défenses (9 points)**\n\nQuestion 3.1 (4 points) - **4/4 points**\n- Phishing: 1/1 point - Définition précise avec mention de l'ingénierie sociale\n- MITM: 1/1 point - Concept d'interception bien expliqué\n- SQL Injection: 1/1 point - Mécanisme d'injection correctement décrit\n- DDoS: 1/1 point - Principe de saturation clairement exposé\nToutes les attaques sont bien comprises.\n\nQuestion 3.2 (3 points) - **3/3 points**\n- Mesure 1: 1/1 point - Limitation des tentatives/blocage\n- Mesure 2: 1/1 point - Politique de mots de passe complexes\n- Mesure 3: 1/1 point - CAPTCHA et 2FA mentionnés\nExcellente diversité des mesures proposées.\n\nQuestion 3.3 (2 points) - **1,5/2 points**\n- Définition pare-feu: 1/1 point - Définition correcte du filtrage\n- Deux types: 0,5/1 point - "Pare-feu réseau" correct, mais "pare-feu applicatif" n'est pas la terminologie standard attendue (pare-feu logiciel/personnel était plus approprié)\n\n=== RÉSUMÉ ===\n\n**Points forts:**\n- Excellente maîtrise des concepts fondamentaux de sécurité\n- Compréhension solide de la cryptographie avec exemples appropriés\n- Très bonne connaissance des types d'attaques\n- Réponses claires et concises\n- Mesures de protection pertinentes et variées\n\n**Points à améliorer:**\n- Attention à la terminologie précise (pare-feu applicatif vs logiciel/personnel)\n- Quelques réponses pourraient être légèrement plus développées\n\n**Appréciation générale:**\nCopie de très bon niveau démontrant une solide compréhension des enjeux de cybersécurité. L'étudiant maîtrise bien les concepts théoriques et pratiques.\n\nNote totale: 19.50/20	19.5	paper_20251126_190633_copie_cybersecurite_ousmane_ba.pdf	6	2025-11-26 19:06:58.002902	2025-11-26 19:06:58.000163
8	1	12	COPIE D'EXAMEN - BLOCKCHAIN  \nNom: GUEYE\nPrénom: Abdou \nEXERCICE 1: \n1.1) Blockchain: registre numérique décentralisé, transparent et sécurisé  \n1.2) Bloc: contient transactions, hash précédent, timestamp  \n1.3) Décentralisation: plusieurs ordinateurs gèrent le réseau  \nEXERCICE 2: 2.1) Consensus: accord entre les nœuds pour valider\n2.2) PoW: minage avec calculs. Sécurisé mais énergivore. PoS: validation par stake. Moins \nd'énergie.\n EXERCICE 3: \n3.1) Smart contract: contrat automatique. Ex: paiement auto, assurance  \n3.2) Publique: Bitcoin (ouvert). Privée: entreprises (fermé)  \n3.3) Supply chain, santé, identité	=== CORRECTION DÉTAILLÉE ===\n\n**EXERCICE 1: Concepts Fondamentaux (6 points)**\n\n**Question 1.1 (3 points) - Note obtenue: 1,5/3**\n- Définition blockchain: "registre numérique décentralisé" ✓ (0,5/1)\n  * Manque la notion de chaîne de blocs liés cryptographiquement\n- Caractéristiques: "transparent et sécurisé" ✓ (1/2)\n  * Transparence mentionnée (0,5/0,5)\n  * Sécurité mentionnée (0,5/0,5)\n  * Manque: immutabilité et décentralisation explicite\n\n**Question 1.2 (2 points) - Note obtenue: 1,5/2**\n- Définition du bloc: implicite mais acceptable (0,5/0,5)\n- Structure: "transactions, hash précédent, timestamp" ✓ (1/1,5)\n  * Transactions mentionnées (0,5/0,5)\n  * Hash précédent mentionné (0,5/0,5)\n  * Timestamp mentionné (0,5/0,5)\n  * Manque: nonce, hash du bloc\n\n**Question 1.3 (1 point) - Note obtenue: 0,5/1**\n- "Plusieurs ordinateurs gèrent le réseau" ✓ (0,5/1)\n  * Distribution mentionnée mais manque la notion d'absence d'autorité centrale\n\n**EXERCICE 2: Mécanismes de Consensus (6 points)**\n\n**Question 2.1 (2 points) - Note obtenue: 1/2**\n- Définition: "accord entre les nœuds pour valider" ✓ (0,5/1)\n  * Trop succinct mais correct\n- Nécessité: non expliquée (0/1)\n  * Manque: problème des généraux byzantins, coordination décentralisée\n\n**Question 2.2 (4 points) - Note obtenue: 2/4**\n- PoW: "minage avec calculs. Sécurisé mais énergivore" ✓ (1/2)\n  * Principe mentionné (0,5/0,5)\n  * Avantage: sécurité (0,5/0,5)\n  * Inconvénient: consommation énergétique (0,5/0,5)\n  * Manque: exemple concret\n- PoS: "validation par stake. Moins d'énergie" ✓ (1/2)\n  * Principe mentionné (0,5/0,5)\n  * Avantage: efficacité énergétique (0,5/0,5)\n  * Manque: inconvénients, exemple\n\n**EXERCICE 3: Smart Contracts et Applications (8 points)**\n\n**Question 3.1 (3 points) - Note obtenue: 2/3**\n- Définition: "contrat automatique" ✓ (0,5/1,5)\n  * Trop simpliste, manque les détails techniques\n- Exemples: "paiement auto, assurance" ✓ (1,5/1,5)\n  * Deux exemples pertinents\n\n**Question 3.2 (3 points) - Note obtenue: 2/3**\n- Blockchain publique: "Bitcoin (ouvert)" ✓ (1/1,5)\n  * Exemple correct (0,5/0,5)\n  * Caractéristique "ouvert" acceptable (0,5/0,5)\n  * Manque: définition précise\n- Blockchain privée: "entreprises (fermé)" ✓ (1/1,5)\n  * Contexte d'usage mentionné (0,5/0,5)\n  * Caractéristique "fermé" acceptable (0,5/0,5)\n  * Manque: exemple concret, définition précise\n\n**Question 3.3 (2 points) - Note obtenue: 1,5/2**\n- Trois domaines: "Supply chain, santé, identité" ✓ (1,5/2)\n  * Trois domaines pertinents mentionnés\n  * Manque: explication de l'utilisation dans chaque cas\n\n**OBSERVATIONS GÉNÉRALES:**\n- Réponses très concises, parfois trop télégraphiques\n- Compréhension globale correcte mais manque de développement\n- Terminologie appropriée mais explications insuffisantes\n- Exemples pertinents quand donnés\n- Effort de synthèse apprécié mais au détriment de la précision\n\n**TOTAL EXERCICE 1:** 3,5/6\n**TOTAL EXERCICE 2:** 3/6  \n**TOTAL EXERCICE 3:** 5,5/8\n\nNote totale: 12.00/20	12	paper_20251128_111225_0_Copies_Blockchain_copie_blockchain_abdou_gueye.pdf	3	2025-11-28 11:13:06.113536	2025-11-28 11:12:45.366362
9	1	13	COPIE D'EXAMEN - BLOCKCHAIN \nNom: SECK \nPrénom: Marième \nEXERCICE 1: \n1.1) Blockchain = base de données distribuée qui stocke les transactions.\nCaractéristiques: \n- Décentralisée (pas de serveur central)\n- Transparente (tout le monde peut voir)\n- Immuable (impossible de modifier)\n- Sécurisée (cryptographie)\n1.2) Un bloc contient:\n- Hash du bloc précédent\n- Les transactions\n- Un timestamp\n- Son propre hash Tous les blocs sont liés entre eux formant une chaîne.\n1.3) Décentralisation = le réseau est géré par plusieurs ordinateurs (nœuds) au lieu d'un seul serveur \ncentral.\nEXERCICE 2: \n2.1) Mécanisme de consensus: permet à tous les nœuds de se mettre d'accord sur les transactions \nvalides. Nécessaire car il n'y a pas d'autorité centrale pour valider.\n2.2) PoW:\nLes mineurs résolvent des calculs difficiles \n- Avantages: sécurisé\n- Inconvénients: consomme beaucoup d'énergie\nPoS: On choisit les validateurs selon leur mise \n- Avantages: moins d'énergie\n- Inconvénients: favorise les riches\nEXERCICE 3: \n3.1) Smart contract: programme qui s'exécute automatiquement. Exemples: vente automatique de \nmaison, distribution automatique de royalties\n3.2) Publique: tout le monde peut participer (Bitcoin) Privée: seulement les membres autorisés \n(entreprises)\n3.3)\n - Supply chain: suivre les produits\n- Santé: partager dossiers médicaux\n- V ote électronique: votes sécurisés et transparents	=== CORRECTION DÉTAILLÉE ===\n\n**EXERCICE 1: Concepts Fondamentaux (6 points)**\n\n**Question 1.1 (3 points) - Note obtenue: 2,5/3**\n✓ Définition correcte de la blockchain comme base de données distribuée (0,5/0,5)\n✓ Mention du stockage des transactions, mais manque la notion de "chaîne de blocs liés cryptographiquement" (0,3/0,5)\n✓ Caractéristiques bien identifiées:\n  - Décentralisation: correcte (0,5/0,5)\n  - Transparence: correcte (0,5/0,5)\n  - Immutabilité: correcte (0,5/0,5)\n  - Sécurité cryptographique: correcte (0,5/0,5)\n\n**Question 1.2 (2 points) - Note obtenue: 1,8/2**\n✓ Structure du bloc bien décrite (1,5/1,5):\n  - Hash du bloc précédent: correct (0,5/0,5)\n  - Transactions: correct (0,5/0,5)\n  - Timestamp et hash propre: correct (0,5/0,5)\n✓ Explication de la liaison des blocs: correcte mais succincte (0,3/0,5)\n\n**Question 1.3 (1 point) - Note obtenue: 1/1**\n✓ Concept de décentralisation bien expliqué avec la notion de nœuds multiples vs serveur central (1/1)\n\n**EXERCICE 2: Mécanismes de Consensus (6 points)**\n\n**Question 2.1 (2 points) - Note obtenue: 1,5/2**\n✓ Définition du mécanisme de consensus: correcte (1/1)\n✓ Nécessité expliquée par l'absence d'autorité centrale mais manque la référence au problème des généraux byzantins (0,5/1)\n\n**Question 2.2 (4 points) - Note obtenue: 2,5/4**\n**PoW (2 points) - Note: 1,5/2**\n✓ Principe: "calculs difficiles" est correct mais imprécis (0,3/0,5)\n✓ Avantage sécurité: correct (0,5/0,5)\n✓ Inconvénient énergétique: correct (0,5/0,5)\n✗ Manque un exemple concret comme Bitcoin (0/0,5)\n\n**PoS (2 points) - Note: 1/2**\n✓ Principe basé sur la mise: correct (0,5/0,5)\n✓ Avantage énergétique: correct (0,5/0,5)\n✗ Inconvénient "favorise les riches" est simpliste, manque les aspects techniques (0/0,5)\n✗ Manque un exemple comme Ethereum 2.0 (0/0,5)\n\n**EXERCICE 3: Smart Contracts et Applications (8 points)**\n\n**Question 3.1 (3 points) - Note obtenue: 2,5/3**\n✓ Définition smart contract: "programme qui s'exécute automatiquement" est correcte mais incomplète (1/1,5)\n✓ Exemples pertinents:\n  - Vente automatique de maison: bon exemple (0,5/0,5)\n  - Distribution de royalties: bon exemple (0,5/0,5)\n  - Manque la précision sur l'immutabilité et les conditions prédéfinies (0,5/0,5)\n\n**Question 3.2 (3 points) - Note obtenue: 2,5/3**\n✓ Blockchain publique: définition correcte avec exemple Bitcoin (1/1,5)\n✓ Blockchain privée: définition correcte mais exemple trop générique "entreprises" au lieu d'un nom précis (1/1,5)\n✓ Distinction claire entre les deux types (0,5/0)\n\n**Question 3.3 (2 points) - Note obtenue: 1,8/2**\n✓ Trois domaines identifiés:\n  - Supply chain: explication correcte mais très succincte (0,5/0,67)\n  - Santé: correct mais manque de précision sur la sécurisation (0,5/0,67)\n  - Vote électronique: bien expliqué avec transparence et sécurité (0,67/0,67)\n✗ Explications trop brèves, manquent de détails techniques (0,13/0)\n\n**POINTS POSITIFS:**\n- Bonne compréhension générale des concepts\n- Exemples pertinents\n- Structure claire des réponses\n- Terminologie appropriée\n\n**POINTS À AMÉLIORER:**\n- Développer davantage les explications techniques\n- Ajouter des exemples concrets (Bitcoin, Ethereum)\n- Approfondir les mécanismes de consensus\n- Préciser les définitions (smart contracts notamment)\n\nNote totale: 13.80/20	13.8	paper_20251128_111245_1_Copies_Blockchain_copie_blockchain_cheikh_fall.pdf	3	2025-11-28 11:13:26.789843	2025-11-28 11:13:06.624038
10	1	14	COPIE D'EXAMEN - BLOCKCHAIN \nNom: SECK \nPrénom: Marième \nEXERCICE 1: \n1.1) Blockchain = base de données distribuée qui stocke les transactions.\nCaractéristiques: \n- Décentralisée (pas de serveur central)\n- Transparente (tout le monde peut voir)\n- Immuable (impossible de modifier)\n- Sécurisée (cryptographie)\n1.2) Un bloc contient:\n- Hash du bloc précédent\n- Les transactions\n- Un timestamp\n- Son propre hash Tous les blocs sont liés entre eux formant une chaîne.\n1.3) Décentralisation = le réseau est géré par plusieurs ordinateurs (nœuds) au lieu d'un seul serveur \ncentral.\nEXERCICE 2: \n2.1) Mécanisme de consensus: permet à tous les nœuds de se mettre d'accord sur les transactions \nvalides. Nécessaire car il n'y a pas d'autorité centrale pour valider.\n2.2) PoW:\nLes mineurs résolvent des calculs difficiles \n- Avantages: sécurisé\n- Inconvénients: consomme beaucoup d'énergie\nPoS: On choisit les validateurs selon leur mise \n- Avantages: moins d'énergie\n- Inconvénients: favorise les riches\nEXERCICE 3: \n3.1) Smart contract: programme qui s'exécute automatiquement. Exemples: vente automatique de \nmaison, distribution automatique de royalties\n3.2) Publique: tout le monde peut participer (Bitcoin) Privée: seulement les membres autorisés \n(entreprises)\n3.3)\n - Supply chain: suivre les produits\n- Santé: partager dossiers médicaux\n- V ote électronique: votes sécurisés et transparents	=== CORRECTION DÉTAILLÉE ===\n\n**EXERCICE 1: Concepts Fondamentaux (6 points)**\n\n**Question 1.1 (3 points) - Note obtenue: 2,5/3**\n- Définition blockchain: 1/1 point ✓\n  * "Base de données distribuée qui stocke les transactions" - définition correcte\n- Caractéristiques principales: 1,5/2 points\n  * Décentralisation: 0,5/0,5 ✓\n  * Transparence: 0,5/0,5 ✓ \n  * Immutabilité: 0,5/0,5 ✓\n  * Sécurité cryptographique: 0/0,5 ✗ (mentionnée mais pas développée)\n\n**Question 1.2 (2 points) - Note obtenue: 1,5/2**\n- Définition d'un bloc: 0,5/0,5 ✓ (implicite dans la réponse)\n- Structure du bloc: 1/1,5 points\n  * Hash du bloc précédent: 0,5/0,5 ✓\n  * Transactions: 0,5/0,5 ✓\n  * Timestamp: 0,5/0,5 ✓\n  * Hash du bloc et nonce: 0/0,5 ✗ (hash mentionné mais nonce absent)\n\n**Question 1.3 (1 point) - Note obtenue: 1/1**\n- Concept de décentralisation: 1/1 ✓\n  * Explication claire avec nœuds vs serveur central\n\n**EXERCICE 2: Mécanismes de Consensus (6 points)**\n\n**Question 2.1 (2 points) - Note obtenue: 1,5/2**\n- Définition mécanisme de consensus: 1/1 ✓\n  * "Permet à tous les nœuds de se mettre d'accord" - correct\n- Nécessité: 0,5/1 point\n  * Absence d'autorité centrale mentionnée: 0,5/0,5 ✓\n  * Problème des généraux byzantins non mentionné: 0/0,5 ✗\n\n**Question 2.2 (4 points) - Note obtenue: 2,5/4**\n- Proof of Work: 1,5/2 points\n  * Principe: 0,5/0,5 ✓ ("mineurs résolvent des calculs difficiles")\n  * Avantages: 0,5/0,5 ✓ (sécurisé)\n  * Inconvénients: 0,5/0,5 ✓ (consommation énergétique)\n  * Exemple manquant: 0/0,5 ✗\n- Proof of Stake: 1/2 points\n  * Principe: 0,5/0,5 ✓ ("choisit validateurs selon leur mise")\n  * Avantages: 0,5/0,5 ✓ (moins d'énergie)\n  * Inconvénients: 0/0,5 ✗ ("favorise les riches" trop simpliste)\n  * Exemple manquant: 0/0,5 ✗\n\n**EXERCICE 3: Smart Contracts et Applications (8 points)**\n\n**Question 3.1 (3 points) - Note obtenue: 2,5/3**\n- Définition smart contract: 1/1,5 point\n  * "Programme qui s'exécute automatiquement": 0,5/0,5 ✓\n  * Conditions prédéfinies non mentionnées: 0/0,5 ✗\n  * Immutabilité non mentionnée: 0/0,5 ✗\n- Exemples: 1,5/1,5 ✓\n  * Vente automatique de maison: 0,5/0,5 ✓\n  * Distribution automatique de royalties: 0,5/0,5 ✓\n  * Bonus pour créativité: 0,5/0,5 ✓\n\n**Question 3.2 (3 points) - Note obtenue: 2/3**\n- Blockchain publique: 1/1,5 point\n  * Définition partielle: 0,5/0,5 ✓ ("tout le monde peut participer")\n  * Exemple: 0,5/0,5 ✓ (Bitcoin)\n  * Transparence totale non développée: 0/0,5 ✗\n- Blockchain privée: 1/1,5 point\n  * Définition correcte: 0,5/0,5 ✓ ("membres autorisés")\n  * Exemple générique: 0,5/0,5 ✓ (entreprises)\n  * Confidentialité non mentionnée: 0/0,5 ✗\n\n**Question 3.3 (2 points) - Note obtenue: 2/2**\n- Trois domaines bien identifiés: 2/2 ✓\n  * Supply chain avec explication: 0,67/0,67 ✓\n  * Santé avec explication: 0,67/0,67 ✓\n  * Vote électronique avec explication: 0,66/0,66 ✓\n\n**POINTS POSITIFS:**\n- Bonne compréhension générale des concepts\n- Réponses claires et concises\n- Exemples pertinents pour les smart contracts\n- Domaines d'application bien choisis\n\n**POINTS À AMÉLIORER:**\n- Manque de précision technique (nonce, problème byzantin)\n- Exemples concrets manquants (Bitcoin pour PoW, Ethereum pour PoS)\n- Développement insuffisant de certains concepts\n- Terminologie parfois approximative\n\nNote totale: 13.00/20	13	paper_20251128_111306_2_Copies_Blockchain_copie_blockchain_marieme_seck.pdf	3	2025-11-28 11:13:27.594074	2025-11-28 11:13:27.59301
\.


--
-- Data for Name: subjects; Type: TABLE DATA; Schema: public; Owner: exam_user
--

COPY public.subjects (id, title, content, rubric, filename, creator_id, created_at, is_active, ec_id) FROM stdin;
1	Examen Blockchain	════════════════════════════════════════════════════════\n═══ EXAMEN DE BLOCKCHAIN Durée: 2 heures Coefficient: 3 \n════════════════════════════════════════════════════════\n═══ Nom: BOUNGUELE Prénom: Serge  \n════════════════════════════════════════════════════════\n═══ EXERCICE 1: Concepts Fondamentaux (6 points) \n1.1) Définissez ce qu'est une blockchain et expliquez ses caractéristiques principales. (3 points)\n1.2) Qu'est-ce qu'un bloc dans une blockchain? Décrivez sa structure. (2 points)\n1.3) Expliquez le concept de décentralisation dans le contexte blockchain. (1 point) \n════════════════════════════════════════════════════════\n═══ EXERCICE 2: Mécanismes de Consensus (6 points)\n2.1) Qu'est-ce qu'un mécanisme de consensus? Pourquoi est-il nécessaire? (2 points)\n2.2) Comparez Proof of Work (PoW) et Proof of Stake (PoS):\n- Principe de fonctionnement\n- Avantages et inconvénients (4 points) \n════════════════════════════════════════════════════════\n═══ EXERCICE 3: Smart Contracts et Applications (8 points)\n3.1) Qu'est-ce qu'un smart contract? Donnez deux exemples d'utilisation. (3 points)\n3.2) Expliquez la différence entre blockchain publique et blockchain privée. Donnez un exemple de \nchaque. (3 points)\n3.3) Citez trois domaines d'application de la blockchain (hors cryptomonnaies) et expliquez \nbrièvement comment elle est utilisée dans chaque cas. (2 points) \n════════════════════════════════════════════════════════\n═══ TOTAL: 20 POINTS	=== BARÈME DE NOTATION ===\n\n**EXERCICE 1: Concepts Fondamentaux (6 points)**\n\n**Question 1.1 (3 points):**\n- Définition de la blockchain: 1 point\n  * Base de données distribuée/registre décentralisé (0,5 pt)\n  * Chaîne de blocs liés cryptographiquement (0,5 pt)\n- Caractéristiques principales: 2 points\n  * Immutabilité/inaltérabilité (0,5 pt)\n  * Transparence/traçabilité (0,5 pt)\n  * Décentralisation (0,5 pt)\n  * Sécurité cryptographique (0,5 pt)\n\n**Question 1.2 (2 points):**\n- Définition d'un bloc: 0,5 point\n  * Unité de stockage de données dans la blockchain\n- Structure du bloc: 1,5 point\n  * En-tête/header avec hash précédent (0,5 pt)\n  * Données/transactions (0,5 pt)\n  * Timestamp, nonce, hash du bloc (0,5 pt)\n\n**Question 1.3 (1 point):**\n- Concept de décentralisation: 1 point\n  * Absence d'autorité centrale (0,5 pt)\n  * Distribution sur plusieurs nœuds/participants (0,5 pt)\n\n**EXERCICE 2: Mécanismes de Consensus (6 points)**\n\n**Question 2.1 (2 points):**\n- Définition mécanisme de consensus: 1 point\n  * Protocole pour valider les transactions/blocs\n- Nécessité: 1 point\n  * Résoudre le problème des généraux byzantins (0,5 pt)\n  * Assurer l'accord entre nœuds décentralisés (0,5 pt)\n\n**Question 2.2 (4 points):**\n- Proof of Work (PoW): 2 points\n  * Principe: résolution de problèmes cryptographiques (0,5 pt)\n  * Avantages: sécurité éprouvée, décentralisation (0,5 pt)\n  * Inconvénients: consommation énergétique élevée (0,5 pt)\n  * Exemple: Bitcoin (0,5 pt)\n- Proof of Stake (PoS): 2 points\n  * Principe: validation basée sur la détention de tokens (0,5 pt)\n  * Avantages: efficacité énergétique, rapidité (0,5 pt)\n  * Inconvénients: centralisation potentielle, "nothing at stake" (0,5 pt)\n  * Exemple: Ethereum 2.0 (0,5 pt)\n\n**EXERCICE 3: Smart Contracts et Applications (8 points)**\n\n**Question 3.1 (3 points):**\n- Définition smart contract: 1,5 point\n  * Programme auto-exécutable sur blockchain (0,5 pt)\n  * Conditions prédéfinies, exécution automatique (0,5 pt)\n  * Immutable une fois déployé (0,5 pt)\n- Deux exemples d'utilisation: 1,5 point\n  * Assurance automatique (0,5 pt)\n  * Vente/achat automatisé (0,5 pt)\n  * ICO, DeFi, NFT (0,5 pt pour tout autre exemple valide)\n\n**Question 3.2 (3 points):**\n- Blockchain publique: 1,5 point\n  * Définition: ouverte à tous, décentralisée (0,5 pt)\n  * Exemple: Bitcoin, Ethereum (0,5 pt)\n  * Caractéristique: transparence totale (0,5 pt)\n- Blockchain privée: 1,5 point\n  * Définition: accès restreint, contrôlée (0,5 pt)\n  * Exemple: Hyperledger Fabric, R3 Corda (0,5 pt)\n  * Caractéristique: confidentialité (0,5 pt)\n\n**Question 3.3 (2 points):**\n- Trois domaines d'application: 2 points (0,67 pt par domaine bien expliqué)\n  * Supply chain: traçabilité des produits\n  * Santé: sécurisation des dossiers médicaux\n  * Immobilier: registres fonciers numériques\n  * Vote électronique: transparence et vérifiabilité\n  * Identité numérique: gestion décentralisée\n  * Propriété intellectuelle: horodatage et preuve\n\n**TOTAL: 20 POINTS**\n\n**Critères généraux de notation:**\n- Précision technique: importance de la terminologie correcte\n- Clarté de l'explication: capacité à expliquer simplement\n- Exemples pertinents: illustration concrète des concepts\n- Cohérence: logique dans l'argumentation	subject_20251126_172453_sujet_blockchain.pdf	3	2025-11-26 17:25:13.680947	t	\N
2	Cybersécurité	════════════════════════════════════════════════════════\n═══ EXAMEN DE CYBERSÉCURITÉ Durée: 2 heures Coefficient: 3 \n════════════════════════════════════════════════════════\n═══ Nom: MBAYE NDIAYE Prénom: Samb  \n════════════════════════════════════════════════════════\n═══ EXERCICE 1: Concepts Fondamentaux (5 points) \n1.1) Définissez les trois piliers de la sécurité informatique (CIA Triad). (3 points)\n1.2) Quelle est la différence entre vulnérabilité, menace et risque? (2 points) \n════════════════════════════════════════════════════════\n═══ EXERCICE 2: Cryptographie (6 points)\n2.1) Expliquez la différence entre chiffrement symétrique et asymétrique.\nDonnez un exemple d'algorithme pour chacun. (3 points) \n2.2) Qu'est-ce qu'une fonction de hachage? Citez deux algorithmes de hachage couramment utilisés.\n(2 points)\n2.3) Expliquez brièvement le fonctionnement des certificats SSL/TLS. (1 point) \n════════════════════════════════════════════════════════\n═══ EXERCICE 3: Attaques et Défenses (9 points)\n3.1) Décrivez les types d'attaques suivants:\na) Phishing (1 point) \nb) Man-in-the-Middle (MITM) (1 point) \nc) SQL Injection (1 point)\nd) DDoS (Distributed Denial of Service) (1 point)\n3.2) Proposez trois mesures de protection contre les attaques par force brute sur les mots de passe. \n(3 points)\n3.3) Qu'est-ce qu'un pare-feu (firewall)? Citez deux types de pare-feu. (2 points) \n════════════════════════════════════════════════════════\n═══ TOTAL: 20 POINTS	=== BARÈME DE NOTATION ===\n\n**EXERCICE 1: Concepts Fondamentaux (5 points)**\n\nQuestion 1.1 (3 points):\n- Confidentialité: 1 point - Définition correcte (protection contre l'accès non autorisé aux données)\n- Intégrité: 1 point - Définition correcte (assurance que les données n'ont pas été modifiées)\n- Disponibilité: 1 point - Définition correcte (garantie d'accès aux ressources quand nécessaire)\n\nQuestion 1.2 (2 points):\n- Vulnérabilité: 0,7 point - Faille ou faiblesse dans un système\n- Menace: 0,7 point - Danger potentiel qui peut exploiter une vulnérabilité\n- Risque: 0,6 point - Probabilité qu'une menace exploite une vulnérabilité et ses conséquences\n\n**EXERCICE 2: Cryptographie (6 points)**\n\nQuestion 2.1 (3 points):\n- Chiffrement symétrique: 1 point - Même clé pour chiffrer et déchiffrer\n- Exemple symétrique: 0,5 point - AES, DES, 3DES, ou autre algorithme valide\n- Chiffrement asymétrique: 1 point - Paire de clés (publique/privée)\n- Exemple asymétrique: 0,5 point - RSA, ECC, DSA, ou autre algorithme valide\n\nQuestion 2.2 (2 points):\n- Définition fonction de hachage: 1 point - Fonction qui transforme des données en empreinte de taille fixe\n- Deux algorithmes: 1 point - SHA-256, SHA-1, MD5, SHA-3, BLAKE2, etc. (0,5 point chacun)\n\nQuestion 2.3 (1 point):\n- Fonctionnement SSL/TLS: 1 point - Authentification du serveur, établissement de canal sécurisé, chiffrement des communications\n\n**EXERCICE 3: Attaques et Défenses (9 points)**\n\nQuestion 3.1 (4 points):\n- Phishing: 1 point - Technique d'ingénierie sociale pour voler des informations sensibles via de faux messages\n- MITM: 1 point - Interception et manipulation des communications entre deux parties\n- SQL Injection: 1 point - Injection de code SQL malveillant dans les requêtes d'une application\n- DDoS: 1 point - Attaque visant à rendre un service indisponible en le saturant de requêtes\n\nQuestion 3.2 (3 points):\n- Mesure 1: 1 point - Limitation du nombre de tentatives / verrouillage temporaire\n- Mesure 2: 1 point - Politique de mots de passe forts / complexité\n- Mesure 3: 1 point - Authentification multi-facteurs (2FA/MFA) / CAPTCHA / délais progressifs\n\nQuestion 3.3 (2 points):\n- Définition pare-feu: 1 point - Système de sécurité qui contrôle le trafic réseau selon des règles prédéfinies\n- Deux types: 1 point - Pare-feu réseau/matériel et pare-feu logiciel/personnel (0,5 point chacun)\n\n**Total: 20 points**	subject_20251126_183139_sujet_cybersecurite.pdf	6	2025-11-26 18:31:54.637665	t	\N
\.


--
-- Data for Name: ues; Type: TABLE DATA; Schema: public; Owner: exam_user
--

COPY public.ues (id, semester_id, code, name, credits, is_active, created_at) FROM stdin;
\.


--
-- Data for Name: users; Type: TABLE DATA; Schema: public; Owner: exam_user
--

COPY public.users (id, email, password_hash, full_name, role, is_active, created_at, last_login) FROM stdin;
8	aminata.diop@temp.edu	$2b$12$ct.yGs7QqQGJCB0d7fR3w.TCU.pZJ/GVCdmsXoWEJjBly4g.6xl4m	Aminata Diop	STUDENT	t	2025-11-26 18:34:14.218155	\N
10	ba@rtn.sn	$2b$12$xW081QftFMHujTgX.qk4CO9vORK73akeyRYgb41EjHojLKN.AKWiW	Ousmane BA	STUDENT	t	2025-11-26 18:59:04.234742	2025-11-28 11:26:49.004819
1	sergio@rtn.sn	$2b$12$ObTuErZCHUceHF9HH8L3deCurR6MrACGgVUTf1Ce9blDYduMqlcXa	sergio	ADMIN	t	2025-11-26 12:01:32.479969	2025-11-28 11:27:07.077903
9	fatou@rtn.sn	$2b$12$yUp.zOIkxEoX3xznWnNNVe4kwGZ52wUX3S.NV2f6oaP7k4mwk0ibK	Fatou SOW	STUDENT	t	2025-11-26 18:37:56.655024	2025-11-28 11:27:28.580344
4	abdou@ec2lt.sn	$2b$12$uIhhyw07HcrJRb5Bm8ABpuJAbZeIlhaNZVWLz7lILrW6NdDz48V6W	Abdou GUEYE	STUDENT	t	2025-11-26 17:27:56.412115	2025-11-26 18:35:55.658442
7	amina@rtn.sn	$2b$12$ETHHhy/ujbluCLhMdopMJubTAOjxoq/1syHoH29MRWm3M6RxjiFKu	Aminata DIOP	STUDENT	t	2025-11-26 18:33:48.604725	2025-11-26 18:38:15.692631
2	test@rtn.sn	$2b$12$lKYF2VI85UA.wbQgyWA8.unvGy2lb7rItUXgUUpjZZC2XY4aE2VZ.	test	STUDENT	t	2025-11-26 12:40:46.992186	2025-11-26 14:43:12.209899
11	ousmane@rtn.sn	$2b$12$sgrLu7IpLuxZMEnK6xoULORzqeHMQSywsLmPE9YnYvhVkWPb5HxMO	Ou manette  BA	STUDENT	t	2025-11-26 19:06:33.357274	2025-11-26 19:09:05.7106
6	nasry@rtn.sn	$2b$12$u.e/yGfMbPdLJNnUAns82u9DFNPEbsa0r.PxA.tqd7SoAdL0rzhRy	Nasry Ahamadi	PROFESSOR	t	2025-11-26 18:29:44.96517	2025-11-27 18:26:17.02992
5	cheikh.fall@unchk.sn	$2b$12$6cpE0hzHN5YvrBoz9k9do.SM/0/LLuj47fjuc8N4dw5Frqb1DgRz6	Cheikh FALL	STUDENT	t	2025-11-26 17:45:17.349358	2025-11-26 18:10:02.444245
3	samb@rtn.sn	$2b$12$Mhl/kiYLbT9eYYC1hpFsautDQ00SvaIKj5FnAxxMzRHZB5FMqwpXS	MBAYE NDIAYE SAMB	PROFESSOR	t	2025-11-26 13:42:22.300323	2025-11-28 10:51:39.217586
12	copies.blockchain/blockchain.abdou.gueye@temp.edu	$2b$12$22A4StTBGGFFbER8PmrXM.pOs/I3KrrJN3DRr/wHEQ7M8dyMtGlt2	Copies Blockchain/Blockchain Abdou Gueye	STUDENT	t	2025-11-28 11:12:45.355825	\N
13	copies.blockchain/blockchain.cheikh.fall@temp.edu	$2b$12$EPW5enkjKRWqALjJIaEKreifq9gS.2mcpyPoD5o.2YNtf.FXtHXsq	Copies Blockchain/Blockchain Cheikh Fall	STUDENT	t	2025-11-28 11:13:06.619212	\N
14	copies.blockchain/blockchain.marieme.seck@temp.edu	$2b$12$roc903T3EqHeM.1P0qEntO4JtpFoMbm4X1JCtkPE6TCdQQSvH9xEu	Copies Blockchain/Blockchain Marieme Seck	STUDENT	t	2025-11-28 11:13:27.590985	\N
\.


--
-- Name: correction_history_id_seq; Type: SEQUENCE SET; Schema: public; Owner: exam_user
--

SELECT pg_catalog.setval('public.correction_history_id_seq', 1, true);


--
-- Name: ecs_id_seq; Type: SEQUENCE SET; Schema: public; Owner: exam_user
--

SELECT pg_catalog.setval('public.ecs_id_seq', 1, false);


--
-- Name: formations_id_seq; Type: SEQUENCE SET; Schema: public; Owner: exam_user
--

SELECT pg_catalog.setval('public.formations_id_seq', 1, false);


--
-- Name: reclamations_id_seq; Type: SEQUENCE SET; Schema: public; Owner: exam_user
--

SELECT pg_catalog.setval('public.reclamations_id_seq', 2, true);


--
-- Name: semesters_id_seq; Type: SEQUENCE SET; Schema: public; Owner: exam_user
--

SELECT pg_catalog.setval('public.semesters_id_seq', 1, false);


--
-- Name: student_papers_id_seq; Type: SEQUENCE SET; Schema: public; Owner: exam_user
--

SELECT pg_catalog.setval('public.student_papers_id_seq', 10, true);


--
-- Name: subjects_id_seq; Type: SEQUENCE SET; Schema: public; Owner: exam_user
--

SELECT pg_catalog.setval('public.subjects_id_seq', 2, true);


--
-- Name: ues_id_seq; Type: SEQUENCE SET; Schema: public; Owner: exam_user
--

SELECT pg_catalog.setval('public.ues_id_seq', 1, false);


--
-- Name: users_id_seq; Type: SEQUENCE SET; Schema: public; Owner: exam_user
--

SELECT pg_catalog.setval('public.users_id_seq', 14, true);


--
-- Name: correction_history correction_history_pkey; Type: CONSTRAINT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.correction_history
    ADD CONSTRAINT correction_history_pkey PRIMARY KEY (id);


--
-- Name: ecs ecs_code_key; Type: CONSTRAINT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.ecs
    ADD CONSTRAINT ecs_code_key UNIQUE (code);


--
-- Name: ecs ecs_pkey; Type: CONSTRAINT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.ecs
    ADD CONSTRAINT ecs_pkey PRIMARY KEY (id);


--
-- Name: formations formations_code_key; Type: CONSTRAINT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.formations
    ADD CONSTRAINT formations_code_key UNIQUE (code);


--
-- Name: formations formations_pkey; Type: CONSTRAINT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.formations
    ADD CONSTRAINT formations_pkey PRIMARY KEY (id);


--
-- Name: reclamations reclamations_pkey; Type: CONSTRAINT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.reclamations
    ADD CONSTRAINT reclamations_pkey PRIMARY KEY (id);


--
-- Name: semesters semesters_pkey; Type: CONSTRAINT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.semesters
    ADD CONSTRAINT semesters_pkey PRIMARY KEY (id);


--
-- Name: student_papers student_papers_pkey; Type: CONSTRAINT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.student_papers
    ADD CONSTRAINT student_papers_pkey PRIMARY KEY (id);


--
-- Name: subjects subjects_pkey; Type: CONSTRAINT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.subjects
    ADD CONSTRAINT subjects_pkey PRIMARY KEY (id);


--
-- Name: ues ues_code_key; Type: CONSTRAINT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.ues
    ADD CONSTRAINT ues_code_key UNIQUE (code);


--
-- Name: ues ues_pkey; Type: CONSTRAINT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.ues
    ADD CONSTRAINT ues_pkey PRIMARY KEY (id);


--
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);


--
-- Name: ix_users_email; Type: INDEX; Schema: public; Owner: exam_user
--

CREATE UNIQUE INDEX ix_users_email ON public.users USING btree (email);


--
-- Name: correction_history correction_history_corrector_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.correction_history
    ADD CONSTRAINT correction_history_corrector_id_fkey FOREIGN KEY (corrector_id) REFERENCES public.users(id);


--
-- Name: correction_history correction_history_paper_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.correction_history
    ADD CONSTRAINT correction_history_paper_id_fkey FOREIGN KEY (paper_id) REFERENCES public.student_papers(id);


--
-- Name: ecs ecs_ue_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.ecs
    ADD CONSTRAINT ecs_ue_id_fkey FOREIGN KEY (ue_id) REFERENCES public.ues(id);


--
-- Name: reclamations reclamations_paper_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.reclamations
    ADD CONSTRAINT reclamations_paper_id_fkey FOREIGN KEY (paper_id) REFERENCES public.student_papers(id);


--
-- Name: reclamations reclamations_responded_by_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.reclamations
    ADD CONSTRAINT reclamations_responded_by_id_fkey FOREIGN KEY (responded_by_id) REFERENCES public.users(id);


--
-- Name: reclamations reclamations_student_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.reclamations
    ADD CONSTRAINT reclamations_student_id_fkey FOREIGN KEY (student_id) REFERENCES public.users(id);


--
-- Name: semesters semesters_formation_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.semesters
    ADD CONSTRAINT semesters_formation_id_fkey FOREIGN KEY (formation_id) REFERENCES public.formations(id);


--
-- Name: student_papers student_papers_corrected_by_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.student_papers
    ADD CONSTRAINT student_papers_corrected_by_id_fkey FOREIGN KEY (corrected_by_id) REFERENCES public.users(id);


--
-- Name: student_papers student_papers_student_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.student_papers
    ADD CONSTRAINT student_papers_student_id_fkey FOREIGN KEY (student_id) REFERENCES public.users(id);


--
-- Name: student_papers student_papers_subject_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.student_papers
    ADD CONSTRAINT student_papers_subject_id_fkey FOREIGN KEY (subject_id) REFERENCES public.subjects(id);


--
-- Name: subjects subjects_creator_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.subjects
    ADD CONSTRAINT subjects_creator_id_fkey FOREIGN KEY (creator_id) REFERENCES public.users(id);


--
-- Name: subjects subjects_ec_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.subjects
    ADD CONSTRAINT subjects_ec_id_fkey FOREIGN KEY (ec_id) REFERENCES public.ecs(id);


--
-- Name: ues ues_semester_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: exam_user
--

ALTER TABLE ONLY public.ues
    ADD CONSTRAINT ues_semester_id_fkey FOREIGN KEY (semester_id) REFERENCES public.semesters(id);


--
-- PostgreSQL database dump complete
--

\unrestrict HAON2lT3thQaPjRQ0JMNHmojwrucdLGSUOWIRG7i2gcdtWMyDPBiegdJhfMavYI

