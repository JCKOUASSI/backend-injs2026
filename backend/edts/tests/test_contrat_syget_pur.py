"""Tests hors ligne du contrat signé SYGET ; aucune application Django/HTTP."""
import hashlib
import hmac
import json
from pathlib import Path
import unittest

from edts.moteur.contrat_syget_pur import (
    ContratSygetInvalide,
    _MAX_CORPS_OCTETS,
    _MAX_PROFONDEUR_JSON,
    verifier_et_parser_corps,
)


FIXTURES = Path(__file__).resolve().parent / "fixtures" / "syget"


def _hmac(secret, corps):
    if isinstance(secret, str):
        secret = secret.encode("utf-8")
    return "sha256=" + hmac.new(secret, corps, hashlib.sha256).hexdigest()


def _entetes_signes(secret, corps, *, type_evenement, cle_idempotence):
    return {
        "Content-Type": "application/json; charset=utf-8",
        "X-SYGET-Signature": _hmac(secret, corps),
        "X-Idempotency-Key": cle_idempotence,
        "X-SYGET-Event-Type": type_evenement,
    }


def _corps_et_entetes_signes(charge, secret):
    corps = json.dumps(
        charge, ensure_ascii=False, separators=(",", ":"), allow_nan=True,
    ).encode("utf-8")
    entetes = _entetes_signes(
        secret,
        corps,
        type_evenement=charge.get("event_type", ""),
        cle_idempotence=charge.get("idempotency_key", ""),
    )
    return corps, entetes


class _BoiteMemoireDeTest:
    """Simulation éphémère de rejeu/ordre ; ce n'est pas une inbox durable."""

    def __init__(self, secret):
        self.secret = secret
        self.octets_par_cle = {}
        self.derniere_version = {}
        self.en_attente = {}
        self.conflits_versions = {}
        self.conflits_idempotence = {}
        self.effets = []

    def recevoir(self, corps, entetes):
        evenement = verifier_et_parser_corps(corps, entetes, self.secret)
        cle = evenement["idempotency_key"]
        empreinte = hashlib.sha256(corps).digest()
        deja_recu = self.octets_par_cle.get(cle)
        if deja_recu is not None:
            empreintes_conflit = self.conflits_idempotence.get(cle)
            if hmac.compare_digest(deja_recu, empreinte):
                return ("REJEU_CONFLIT_IDENTIQUE" if empreintes_conflit
                        else "REJEU_IDENTIQUE")
            if empreintes_conflit is not None and empreinte in empreintes_conflit:
                return "REJEU_CONFLIT_IDENTIQUE"

            self.conflits_idempotence.setdefault(cle, {deja_recu}).add(empreinte)
            uuid = evenement["seance_uuid"]
            version = evenement["version"]
            cle_conflit = (uuid, version)
            en_attente = self.en_attente.get(uuid, {}).get(version)
            conflits = self.conflits_versions.setdefault(
                cle_conflit, [en_attente] if en_attente is not None else [],
            )
            conflits.append(evenement)
            raise RuntimeError("Conflit : même clé, octets différents.")

        uuid = evenement["seance_uuid"]
        version = evenement["version"]
        courante = self.derniere_version.get(uuid, 0)
        if version <= courante:
            raise RuntimeError("Conflit de version dans la simulation.")
        cle_conflit = (uuid, version)
        if cle_conflit in self.conflits_versions:
            self.conflits_versions[cle_conflit].append(evenement)
            self.octets_par_cle[cle] = empreinte
            raise RuntimeError("Conflit de version en attente dans la simulation.")

        en_attente = self.en_attente.setdefault(uuid, {})
        if version > courante + 1:
            deja_en_attente = en_attente.get(version)
            if deja_en_attente is not None:
                cle_conflit = (uuid, version)
                self.conflits_versions.setdefault(
                    cle_conflit, [deja_en_attente],
                ).append(evenement)
                self.octets_par_cle[cle] = empreinte
                raise RuntimeError("Conflit de version en attente dans la simulation.")
            self.octets_par_cle[cle] = empreinte
            en_attente[version] = evenement
            return "EN_ATTENTE_TROU"

        self.octets_par_cle[cle] = empreinte
        self._appliquer(evenement)
        while self.derniere_version[uuid] + 1 in en_attente:
            prochaine_version = self.derniere_version[uuid] + 1
            if (uuid, prochaine_version) in self.conflits_versions:
                break
            suivant = en_attente.pop(prochaine_version)
            self._appliquer(suivant)
        return "APPLIQUE"

    def _appliquer(self, evenement):
        uuid = evenement["seance_uuid"]
        self.effets.append((uuid, evenement["version"], evenement["event_type"]))
        self.derniere_version[uuid] = evenement["version"]


class _ReprogrammationOrigineMemoireDeTest:
    """Ordre d'origine synthétique en mémoire, sans preuve métier durable."""

    PARCOURS_ANNULATION_ATTENDU = [
        "SEANCE_PUBLIEE",
        "SEANCE_DEPUBLIEE",
        "SEANCE_PUBLIEE",
        "SEANCE_ANNULEE",
    ]
    PARCOURS_ANNULATION_DIRECTE = [
        "SEANCE_PUBLIEE",
        "SEANCE_ANNULEE",
    ]

    def __init__(self, secret, *, autoriser_annulation_directe=False):
        self.secret = secret
        # Hypothèse de simulation uniquement ; ce paramètre n'arbitre pas le contrat métier.
        self.autoriser_annulation_directe = autoriser_annulation_directe
        self.annulees_resolues = set()
        self.en_attente_par_origine = {}
        self.en_attente_par_version = {}
        self.derniere_version = {}
        self.historique_par_uuid = {}
        self.evenements_observes = []

    def recevoir(self, corps, entetes):
        evenement = verifier_et_parser_corps(corps, entetes, self.secret)
        if evenement["event_type"] == "SEANCE_REPROGRAMMEE":
            origine = evenement["annulation"]["seance_origine_uuid"]
            if origine not in self.annulees_resolues:
                self.en_attente_par_origine.setdefault(origine, []).append(evenement)
                return "EN_ATTENTE_ORIGINE"
            self.evenements_observes.append(evenement)
            return "OBSERVE"

        uuid = evenement["seance_uuid"]
        version = evenement["version"]
        courante = self.derniere_version.get(uuid, 0)
        if version <= courante:
            raise RuntimeError("Conflit de version de l'origine dans la simulation.")
        en_attente = self.en_attente_par_version.setdefault(uuid, {})
        if version in en_attente:
            raise RuntimeError("Conflit de version en attente de l'origine.")
        en_attente[version] = evenement
        if version > courante + 1:
            return "EN_ATTENTE_VERSION"

        self._appliquer_ordre_contigu(uuid)
        if version in en_attente:
            return "EN_ATTENTE_VERSION"
        if uuid in self.annulees_resolues:
            return "ANNULEE_ET_ORIGINE_RESOLUE"
        return "OBSERVE"

    def _appliquer_ordre_contigu(self, uuid):
        en_attente = self.en_attente_par_version[uuid]
        while self.derniere_version.get(uuid, 0) + 1 in en_attente:
            version = self.derniere_version.get(uuid, 0) + 1
            evenement = en_attente.pop(version)
            self.evenements_observes.append(evenement)
            historique = self.historique_par_uuid.setdefault(uuid, [])
            historique.append(evenement["event_type"])
            self.derniere_version[uuid] = version
            if evenement["event_type"] == "SEANCE_ANNULEE":
                parcours_complet = historique == self.PARCOURS_ANNULATION_ATTENDU
                parcours_direct = (
                    self.autoriser_annulation_directe
                    and historique == self.PARCOURS_ANNULATION_DIRECTE
                )
                if parcours_complet or parcours_direct:
                    self.annulees_resolues.add(uuid)
                    reprogrammations = self.en_attente_par_origine.pop(uuid, [])
                    self.evenements_observes.extend(reprogrammations)


class ContratSygetVecteursTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        manifeste = json.loads((FIXTURES / "manifeste.json").read_bytes())
        # Clé publique, uniquement pour ces tests hors ligne ; jamais injectée
        # dans la configuration d'un service.
        cls.secret_test = manifeste["secret_test_public"]
        cls.evenements = {
            evenement["fichier"]: evenement
            for evenement in manifeste["evenements"]
        }
        cls.octets = {
            nom: (FIXTURES / nom).read_bytes()
            for nom in ("publication.json", "modification.json", "cloture.json")
        }
        manifeste_cycle = json.loads((FIXTURES / "manifeste_cycle.json").read_bytes())
        cls.secret_cycle_test = manifeste_cycle["secret_test_public"]
        cls.evenements_cycle = {
            evenement["fichier"]: evenement
            for evenement in manifeste_cycle["evenements"]
        }
        cls.octets_cycle = {
            nom: (FIXTURES / nom).read_bytes()
            for nom in cls.evenements_cycle
        }

    def _vecteur(self, nom):
        entree = self.evenements[nom]
        return self.octets[nom], dict(entree["headers"])

    def _vecteur_cycle(self, nom):
        entree = self.evenements_cycle[nom]
        return self.octets_cycle[nom], dict(entree["headers"])

    def test_signatures_exactes_et_champs_de_cycle(self):
        publication, entetes_publication = self._vecteur("publication.json")
        modification, entetes_modification = self._vecteur("modification.json")
        cloture, entetes_cloture = self._vecteur("cloture.json")

        v1 = verifier_et_parser_corps(publication, entetes_publication, self.secret_test)
        v2 = verifier_et_parser_corps(modification, entetes_modification, self.secret_test)
        v3 = verifier_et_parser_corps(cloture, entetes_cloture, self.secret_test)
        self.assertEqual(
            [(v["event_type"], v["version"]) for v in (v1, v2, v3)],
            [("SEANCE_PUBLIEE", 1), ("SEANCE_MODIFIEE", 2), ("SEANCE_CLOTUREE", 3)],
        )
        self.assertEqual(len(v1["groupes"]), 2)
        self.assertEqual(v1["groupes"], v2["groupes"])
        self.assertEqual(v1["programmation"]["date"], v2["programmation"]["date"])
        self.assertNotEqual(
            (v1["programmation"]["heure_debut"], v1["programmation"]["heure_fin"]),
            (v2["programmation"]["heure_debut"], v2["programmation"]["heure_fin"]),
        )

    def test_noms_entetes_insensibles_a_la_casse(self):
        corps, entetes = self._vecteur("publication.json")
        minuscules = {nom.lower(): valeur for nom, valeur in entetes.items()}
        resultat = verifier_et_parser_corps(corps, minuscules, self.secret_test)
        self.assertEqual(resultat["event_type"], "SEANCE_PUBLIEE")

    def test_octet_ou_espace_ajoute_avec_ancienne_signature_refuse(self):
        corps, entetes = self._vecteur("publication.json")
        for suffixe in (b"\x00", b" "):
            with self.subTest(suffixe=suffixe), self.assertRaises(ContratSygetInvalide):
                verifier_et_parser_corps(corps + suffixe, entetes, self.secret_test)

    def test_signature_invalide_refusee(self):
        corps, entetes = self._vecteur("publication.json")
        entetes["X-SYGET-Signature"] = "sha256=" + ("0" * 64)
        with self.assertRaises(ContratSygetInvalide):
            verifier_et_parser_corps(corps, entetes, self.secret_test)

    def test_en_tetes_contradictoires_refuses(self):
        corps, entetes = self._vecteur("publication.json")
        entetes["X-SYGET-Event-Type"] = "SEANCE_CLOTUREE"
        with self.assertRaises(ContratSygetInvalide):
            verifier_et_parser_corps(corps, entetes, self.secret_test)

        corps, entetes = self._vecteur("publication.json")
        entetes["X-Idempotency-Key"] = "syget:contradictoire"
        with self.assertRaises(ContratSygetInvalide):
            verifier_et_parser_corps(corps, entetes, self.secret_test)

    def test_uuid_mal_forme_refuse_apres_signature_valide(self):
        charge = json.loads(self.octets["publication.json"])
        charge["seance_uuid"] = "pas-un-uuid"
        charge["idempotency_key"] = "syget:pas-un-uuid:v1:SEANCE_PUBLIEE"
        corps, entetes = _corps_et_entetes_signes(charge, self.secret_test)
        with self.assertRaises(ContratSygetInvalide):
            verifier_et_parser_corps(corps, entetes, self.secret_test)

    def test_version_positive_et_non_booleenne(self):
        for version in (0, -1, True, 1.0, "1"):
            with self.subTest(version=version):
                charge = json.loads(self.octets["publication.json"])
                charge["version"] = version
                charge["idempotency_key"] = (
                    f"syget:{charge['seance_uuid']}:v{version}:SEANCE_PUBLIEE"
                )
                corps, entetes = _corps_et_entetes_signes(charge, self.secret_test)
                with self.assertRaises(ContratSygetInvalide):
                    verifier_et_parser_corps(corps, entetes, self.secret_test)

    def test_type_inconnu_refuse_apres_signature_valide(self):
        charge = json.loads(self.octets["publication.json"])
        charge["event_type"] = "SEANCE_INCONNUE"
        charge["idempotency_key"] = (
            f"syget:{charge['seance_uuid']}:v1:SEANCE_INCONNUE"
        )
        corps, entetes = _corps_et_entetes_signes(charge, self.secret_test)
        with self.assertRaises(ContratSygetInvalide):
            verifier_et_parser_corps(corps, entetes, self.secret_test)

    def test_cle_json_dupliquee_refusee_meme_si_re_signee(self):
        corps, entetes = self._vecteur("publication.json")
        corps_duplique = corps.replace(
            b'"source":', b'"source":"SYGET-INJS","source":', 1,
        )
        entetes["X-SYGET-Signature"] = _hmac(self.secret_test, corps_duplique)
        with self.assertRaises(ContratSygetInvalide):
            verifier_et_parser_corps(corps_duplique, entetes, self.secret_test)

    def test_nombres_non_finis_refuses_meme_si_re_signes(self):
        corps, entetes_originaux = self._vecteur("publication.json")
        for valeur in (b"NaN", b"Infinity", b"-Infinity", b"1e999", b"-1e999"):
            with self.subTest(valeur=valeur):
                corps_non_fini = corps[:-1] + b',"extension_test":' + valeur + b'}'
                entetes = dict(entetes_originaux)
                entetes["X-SYGET-Signature"] = _hmac(
                    self.secret_test, corps_non_fini,
                )
                with self.assertRaises(ContratSygetInvalide):
                    verifier_et_parser_corps(corps_non_fini, entetes, self.secret_test)

    def test_uuid_canonique_minuscule_avec_tirets_et_formes_non_canoniques_refusees(self):
        corps, entetes = self._vecteur("publication.json")
        valide = verifier_et_parser_corps(corps, entetes, self.secret_test)
        uuid_canonique = valide["seance_uuid"]
        self.assertEqual(uuid_canonique, uuid_canonique.lower())
        self.assertEqual(len(uuid_canonique), 36)
        self.assertEqual([i for i, c in enumerate(uuid_canonique) if c == "-"],
                         [8, 13, 18, 23])

        for uuid_non_canonique in (
            uuid_canonique.upper(), uuid_canonique.replace("-", ""),
        ):
            with self.subTest(uuid=uuid_non_canonique):
                charge = json.loads(corps)
                charge["seance_uuid"] = uuid_non_canonique
                charge["idempotency_key"] = (
                    f"syget:{uuid_non_canonique}:v1:SEANCE_PUBLIEE"
                )
                corps_signe, entetes_signees = _corps_et_entetes_signes(
                    charge, self.secret_test,
                )
                with self.assertRaises(ContratSygetInvalide):
                    verifier_et_parser_corps(
                        corps_signe, entetes_signees, self.secret_test,
                    )

    def test_json_trop_profond_et_trop_volumineux_refuse_de_facon_maitrisee(self):
        corps, entetes_originaux = self._vecteur("publication.json")
        profond = _MAX_PROFONDEUR_JSON + 1
        corps_profond = (
            corps[:-1] + b',"extension_test":' + b"[" * profond
            + b"0" + b"]" * profond + b"}"
        )
        entetes_profondes = dict(entetes_originaux)
        entetes_profondes["X-SYGET-Signature"] = _hmac(
            self.secret_test, corps_profond,
        )
        with self.assertRaises(ContratSygetInvalide):
            verifier_et_parser_corps(corps_profond, entetes_profondes, self.secret_test)

        corps_volumineux = corps[:-1] + b',"extension_test":"' + (
            b"x" * (_MAX_CORPS_OCTETS + 1)
        ) + b'"}'
        entetes_volumineuses = dict(entetes_originaux)
        entetes_volumineuses["X-SYGET-Signature"] = _hmac(
            self.secret_test, corps_volumineux,
        )
        with self.assertRaises(ContratSygetInvalide):
            verifier_et_parser_corps(
                corps_volumineux, entetes_volumineuses, self.secret_test,
            )

    def test_json_malforme_et_utf8_invalide_refuses_apres_signature_valide(self):
        for corps in (b"{", self.octets["publication.json"] + b"\xff"):
            with self.subTest(longueur=len(corps)):
                entetes = _entetes_signes(
                    self.secret_test,
                    corps,
                    type_evenement="SEANCE_PUBLIEE",
                    cle_idempotence="syget:test:v1:SEANCE_PUBLIEE",
                )
                with self.assertRaises(ContratSygetInvalide):
                    verifier_et_parser_corps(corps, entetes, self.secret_test)

    def test_enveloppe_minimale_ne_fabrique_pas_les_champs_facultatifs(self):
        original = json.loads(self.octets["publication.json"])
        charge = {
            "source": "SYGET-INJS",
            "seance_uuid": original["seance_uuid"],
            "version": 1,
            "event_type": "SEANCE_PUBLIEE",
            "idempotency_key": (
                f"syget:{original['seance_uuid']}:v1:SEANCE_PUBLIEE"
            ),
        }
        corps, entetes = _corps_et_entetes_signes(charge, self.secret_test)
        resultat = verifier_et_parser_corps(corps, entetes, self.secret_test)
        self.assertNotIn("groupes", resultat)
        self.assertNotIn("enseignant", resultat)
        self.assertNotIn("salle", resultat)

    def test_entetes_dupliquees_apres_normalisation_refusees(self):
        corps, entetes = self._vecteur("publication.json")
        entetes["x-idempotency-key"] = entetes["X-Idempotency-Key"]
        with self.assertRaises(ContratSygetInvalide):
            verifier_et_parser_corps(corps, entetes, self.secret_test)


    def test_rejeu_des_memes_octets_ne_produit_pas_un_second_effet(self):
        corps, entetes = self._vecteur("publication.json")
        boite = _BoiteMemoireDeTest(self.secret_test)
        self.assertEqual(boite.recevoir(corps, entetes), "APPLIQUE")
        self.assertEqual(boite.recevoir(corps, entetes), "REJEU_IDENTIQUE")
        self.assertEqual(len(boite.effets), 1)

    def test_meme_cle_avec_octets_differents_est_un_conflit(self):
        corps, entetes = self._vecteur("publication.json")
        boite = _BoiteMemoireDeTest(self.secret_test)
        boite.recevoir(corps, entetes)
        corps_reformate = corps + b" "
        entetes_reformatees = dict(entetes)
        entetes_reformatees["X-SYGET-Signature"] = _hmac(
            self.secret_test, corps_reformate,
        )
        with self.assertRaisesRegex(RuntimeError, "même clé, octets différents"):
            boite.recevoir(corps_reformate, entetes_reformatees)
        self.assertEqual(len(boite.effets), 1)

    def test_meme_cle_corps_differents_en_attente_conservent_empreintes_et_rejeux(self):
        modification, h_modification = self._vecteur("modification.json")
        publication, h_publication = self._vecteur("publication.json")
        corps_concurrent = modification + b" "
        h_concurrent = dict(h_modification)
        h_concurrent["X-SYGET-Signature"] = _hmac(
            self.secret_test, corps_concurrent,
        )
        evenement = verifier_et_parser_corps(
            modification, h_modification, self.secret_test,
        )
        empreinte_originale = hashlib.sha256(modification).digest()
        empreinte_concurrente = hashlib.sha256(corps_concurrent).digest()
        boite = _BoiteMemoireDeTest(self.secret_test)

        self.assertEqual(
            boite.recevoir(modification, h_modification), "EN_ATTENTE_TROU",
        )
        with self.assertRaisesRegex(RuntimeError, "même clé, octets différents"):
            boite.recevoir(corps_concurrent, h_concurrent)
        cle = evenement["idempotency_key"]
        uuid = evenement["seance_uuid"]
        self.assertEqual(boite.octets_par_cle[cle], empreinte_originale)
        self.assertEqual(
            boite.conflits_idempotence[cle],
            {empreinte_originale, empreinte_concurrente},
        )
        self.assertEqual(boite.effets, [])
        self.assertEqual(boite.en_attente[uuid][2]["event_type"], "SEANCE_MODIFIEE")

        # Le remplissage de v1 ne draine pas la v2 dont les corps sont en conflit.
        self.assertEqual(boite.recevoir(publication, h_publication), "APPLIQUE")
        self.assertEqual(boite.effets, [(uuid, 1, "SEANCE_PUBLIEE")])
        self.assertEqual(boite.en_attente[uuid][2]["event_type"], "SEANCE_MODIFIEE")

        self.assertEqual(
            boite.recevoir(modification, h_modification), "REJEU_CONFLIT_IDENTIQUE",
        )
        self.assertEqual(
            boite.recevoir(corps_concurrent, h_concurrent), "REJEU_CONFLIT_IDENTIQUE",
        )
        self.assertEqual(boite.conflits_idempotence[cle], {
            empreinte_originale, empreinte_concurrente,
        })
        self.assertEqual(boite.effets, [(uuid, 1, "SEANCE_PUBLIEE")])
        self.assertEqual(boite.en_attente[uuid][2]["event_type"], "SEANCE_MODIFIEE")

    def test_version_2_avant_v1_est_mise_en_attente_puis_appliquee_dans_ordre(self):
        boite = _BoiteMemoireDeTest(self.secret_test)
        corps_v2, entetes_v2 = self._vecteur("modification.json")
        corps_v1, entetes_v1 = self._vecteur("publication.json")
        self.assertEqual(boite.recevoir(corps_v2, entetes_v2), "EN_ATTENTE_TROU")
        self.assertEqual(boite.effets, [])
        self.assertEqual(boite.recevoir(corps_v1, entetes_v1), "APPLIQUE")
        self.assertEqual([effet[1] for effet in boite.effets], [1, 2])
        self.assertEqual([effet[2] for effet in boite.effets],
                         ["SEANCE_PUBLIEE", "SEANCE_MODIFIEE"])

    def test_deux_versions_2_contradictoires_avant_v1_ne_s_ecrasent_pas(self):
        boite = _BoiteMemoireDeTest(self.secret_cycle_test)
        modification, h_modification = self._vecteur("modification.json")
        depub, h_depub = self._vecteur_cycle("depublication.json")
        publication, h_publication = self._vecteur("publication.json")
        evenement_modification = verifier_et_parser_corps(
            modification, h_modification, self.secret_cycle_test,
        )
        evenement_depub = verifier_et_parser_corps(
            depub, h_depub, self.secret_cycle_test,
        )
        uuid = evenement_modification["seance_uuid"]
        self.assertEqual(evenement_depub["seance_uuid"], uuid)
        self.assertEqual(evenement_modification["version"], 2)
        self.assertEqual(evenement_depub["version"], 2)
        self.assertNotEqual(
            evenement_modification["idempotency_key"],
            evenement_depub["idempotency_key"],
        )

        self.assertEqual(boite.recevoir(modification, h_modification), "EN_ATTENTE_TROU")
        with self.assertRaisesRegex(RuntimeError, "Conflit de version en attente"):
            boite.recevoir(depub, h_depub)
        self.assertEqual(boite.effets, [])
        self.assertEqual(
            boite.en_attente[uuid][2]["event_type"], "SEANCE_MODIFIEE",
        )
        self.assertEqual(
            [e["event_type"] for e in boite.conflits_versions[(uuid, 2)]],
            ["SEANCE_MODIFIEE", "SEANCE_DEPUBLIEE"],
        )

        # La publication v1 ne choisit ni n'applique une des versions en conflit.
        self.assertEqual(boite.recevoir(publication, h_publication), "APPLIQUE")
        self.assertEqual([e[1] for e in boite.effets], [1])
        self.assertEqual(boite.en_attente[uuid][2]["event_type"], "SEANCE_MODIFIEE")

        # Un troisième type v2 a encore une clé distincte : il rejoint le conflit,
        # sans remplacer le premier événement en attente ni provoquer d'effet.
        charge_troisieme = json.loads(self.octets["publication.json"])
        charge_troisieme["version"] = 2
        charge_troisieme["idempotency_key"] = (
            f"syget:{uuid}:v2:SEANCE_PUBLIEE"
        )
        troisieme, h_troisieme = _corps_et_entetes_signes(
            charge_troisieme, self.secret_cycle_test,
        )
        evenement_troisieme = verifier_et_parser_corps(
            troisieme, h_troisieme, self.secret_cycle_test,
        )
        self.assertNotEqual(
            evenement_troisieme["idempotency_key"],
            evenement_modification["idempotency_key"],
        )
        self.assertNotEqual(
            evenement_troisieme["idempotency_key"],
            evenement_depub["idempotency_key"],
        )
        with self.assertRaisesRegex(RuntimeError, "Conflit de version en attente"):
            boite.recevoir(troisieme, h_troisieme)
        self.assertEqual([e[1] for e in boite.effets], [1])
        self.assertEqual(boite.en_attente[uuid][2]["event_type"], "SEANCE_MODIFIEE")
        self.assertEqual(
            [e["event_type"] for e in boite.conflits_versions[(uuid, 2)]],
            ["SEANCE_MODIFIEE", "SEANCE_DEPUBLIEE", "SEANCE_PUBLIEE"],
        )

        # Le rejeu exact de la v2 contradictoire est idempotent et ne débloque rien.
        conflit_avant_rejeu = list(boite.conflits_versions[(uuid, 2)])
        self.assertEqual(boite.recevoir(depub, h_depub), "REJEU_IDENTIQUE")
        self.assertEqual(boite.effets, [(uuid, 1, "SEANCE_PUBLIEE")])
        self.assertEqual(boite.en_attente[uuid][2]["event_type"], "SEANCE_MODIFIEE")
        self.assertEqual(boite.conflits_versions[(uuid, 2)], conflit_avant_rejeu)

    def test_publication_v1_suivie_annulation_v2_dans_helper_memoire(self):
        publication, h_publication = self._vecteur("publication.json")
        charge_annulation = json.loads(publication)
        uuid = charge_annulation["seance_uuid"]
        charge_annulation.update({
            "version": 2,
            "event_type": "SEANCE_ANNULEE",
            "idempotency_key": f"syget:{uuid}:v2:SEANCE_ANNULEE",
            "statut": "ANNULEE",
            "seance_syget_id": None,
            "annulation": {
                "annulee": True,
                "motif": "Annulation synthétique v2",
                "seance_origine_uuid": None,
            },
        })
        annulation, h_annulation = _corps_et_entetes_signes(
            charge_annulation, self.secret_test,
        )
        boite = _BoiteMemoireDeTest(self.secret_test)

        self.assertEqual(boite.recevoir(publication, h_publication), "APPLIQUE")
        self.assertEqual(boite.recevoir(annulation, h_annulation), "APPLIQUE")
        self.assertEqual(
            boite.effets,
            [
                (uuid, 1, "SEANCE_PUBLIEE"),
                (uuid, 2, "SEANCE_ANNULEE"),
            ],
        )
        self.assertEqual(boite.derniere_version[uuid], 2)
        self.assertEqual(boite.en_attente[uuid], {})

    def test_origine_annulation_directe_v2_selon_les_deux_hypotheses(self):
        publication, h_publication = self._vecteur("publication.json")
        reprogrammation, h_reprogrammation = self._vecteur_cycle(
            "reprogrammation.json",
        )
        charge_annulation = json.loads(publication)
        origine = charge_annulation["seance_uuid"]
        charge_annulation.update({
            "version": 2,
            "event_type": "SEANCE_ANNULEE",
            "idempotency_key": f"syget:{origine}:v2:SEANCE_ANNULEE",
            "statut": "ANNULEE",
            "seance_syget_id": None,
            "annulation": {
                "annulee": True,
                "motif": "Hypothèse synthétique annulation directe",
                "seance_origine_uuid": None,
            },
        })
        annulation, h_annulation = _corps_et_entetes_signes(
            charge_annulation, self.secret_cycle_test,
        )

        for autorisee in (False, True):
            with self.subTest(autorisation_annulation_directe=autorisee):
                boite = _ReprogrammationOrigineMemoireDeTest(
                    self.secret_cycle_test,
                    autoriser_annulation_directe=autorisee,
                )
                evenement_reprog = verifier_et_parser_corps(
                    reprogrammation, h_reprogrammation, self.secret_cycle_test,
                )
                self.assertEqual(
                    evenement_reprog["annulation"]["seance_origine_uuid"], origine,
                )
                self.assertEqual(
                    boite.recevoir(reprogrammation, h_reprogrammation),
                    "EN_ATTENTE_ORIGINE",
                )
                self.assertEqual(boite.recevoir(publication, h_publication), "OBSERVE")
                resultat_annulation = boite.recevoir(annulation, h_annulation)
                self.assertEqual(
                    boite.historique_par_uuid[origine],
                    ["SEANCE_PUBLIEE", "SEANCE_ANNULEE"],
                )
                self.assertEqual(boite.derniere_version[origine], 2)
                if autorisee:
                    self.assertEqual(
                        resultat_annulation, "ANNULEE_ET_ORIGINE_RESOLUE",
                    )
                    self.assertIn(origine, boite.annulees_resolues)
                    self.assertEqual(
                        [e["event_type"] for e in boite.evenements_observes],
                        ["SEANCE_PUBLIEE", "SEANCE_ANNULEE", "SEANCE_REPROGRAMMEE"],
                    )
                    self.assertNotIn(origine, boite.en_attente_par_origine)
                else:
                    self.assertEqual(resultat_annulation, "OBSERVE")
                    self.assertNotIn(origine, boite.annulees_resolues)
                    self.assertEqual(
                        [e["event_type"] for e in boite.evenements_observes],
                        ["SEANCE_PUBLIEE", "SEANCE_ANNULEE"],
                    )
                    self.assertEqual(
                        len(boite.en_attente_par_origine[origine]), 1,
                    )

    def test_vecteurs_cycle_signes_et_entetes_exactes(self):
        attentes = {
            "depublication.json": ("SEANCE_DEPUBLIEE", 2),
            "republication.json": ("SEANCE_PUBLIEE", 3),
            "annulation.json": ("SEANCE_ANNULEE", 4),
            "reprogrammation.json": ("SEANCE_REPROGRAMMEE", 1),
        }
        evenements = {}
        for nom, (type_attendu, version_attendue) in attentes.items():
            corps, entetes = self._vecteur_cycle(nom)
            self.assertEqual(entetes, self.evenements_cycle[nom]["headers"])
            evenement = verifier_et_parser_corps(
                corps, entetes, self.secret_cycle_test,
            )
            self.assertEqual(evenement["event_type"], type_attendu)
            self.assertEqual(evenement["version"], version_attendue)
            evenements[nom] = evenement

        uuid_annule = evenements["annulation.json"]["seance_uuid"]
        reprogrammation = evenements["reprogrammation.json"]
        self.assertEqual(evenements["republication.json"]["statut"], "PUBLIEE")
        self.assertEqual(reprogrammation["statut"], "PUBLIEE")
        self.assertNotEqual(reprogrammation["seance_uuid"], uuid_annule)
        self.assertEqual(
            reprogrammation["annulation"]["seance_origine_uuid"], uuid_annule,
        )
        self.assertEqual(reprogrammation["version"], 1)

    def test_annulation_accepte_champs_nuls_et_vides_sans_inference_metier(self):
        corps, entetes = self._vecteur_cycle("annulation.json")
        annulation = verifier_et_parser_corps(
            corps, entetes, self.secret_cycle_test,
        )
        self.assertIsNone(annulation["seance_syget_id"])
        self.assertEqual(annulation["enseignant"]["prenom"], "")
        self.assertEqual(annulation["enseignant"]["email"], "")
        self.assertEqual(annulation["salle"]["site_nom"], "")
        self.assertEqual(annulation["salle"]["batiment_nom"], "")
        # L'acceptation syntaxique de ces valeurs n'atteste pas un effacement métier.

    def test_histoires_alternatives_restent_distinctes(self):
        histoire_cloture = [
            verifier_et_parser_corps(*self._vecteur(nom), self.secret_test)
            for nom in ("publication.json", "modification.json", "cloture.json")
        ]
        noms_cycle = (
            "depublication.json", "republication.json", "annulation.json",
        )
        histoire_cycle = [
            verifier_et_parser_corps(*self._vecteur_cycle(nom), self.secret_cycle_test)
            for nom in noms_cycle
        ]
        reprogrammation = verifier_et_parser_corps(
            *self._vecteur_cycle("reprogrammation.json"), self.secret_cycle_test,
        )

        uuid_initial = histoire_cloture[0]["seance_uuid"]
        self.assertEqual([e["version"] for e in histoire_cloture], [1, 2, 3])
        self.assertEqual(
            [e["event_type"] for e in histoire_cloture],
            ["SEANCE_PUBLIEE", "SEANCE_MODIFIEE", "SEANCE_CLOTUREE"],
        )
        self.assertEqual([e["version"] for e in histoire_cycle], [2, 3, 4])
        self.assertEqual(
            [e["event_type"] for e in histoire_cycle],
            ["SEANCE_DEPUBLIEE", "SEANCE_PUBLIEE", "SEANCE_ANNULEE"],
        )
        self.assertTrue(all(e["seance_uuid"] == uuid_initial for e in histoire_cloture))
        self.assertTrue(all(e["seance_uuid"] == uuid_initial for e in histoire_cycle))
        self.assertNotEqual(reprogrammation["seance_uuid"], uuid_initial)
        self.assertEqual(reprogrammation["version"], 1)
        self.assertEqual(
            reprogrammation["annulation"]["seance_origine_uuid"], uuid_initial,
        )

    def test_types_alternatifs_meme_version_sont_conflits_malgre_cles_distinctes(self):
        publication, h_publication = self._vecteur("publication.json")
        modification, h_modification = self._vecteur("modification.json")
        cloture, h_cloture = self._vecteur("cloture.json")
        depub, h_depub = self._vecteur_cycle("depublication.json")
        republ, h_republ = self._vecteur_cycle("republication.json")

        boite_v2 = _BoiteMemoireDeTest(self.secret_test)
        boite_v2.recevoir(publication, h_publication)
        boite_v2.recevoir(modification, h_modification)
        modifie = verifier_et_parser_corps(modification, h_modification, self.secret_test)
        depublie = verifier_et_parser_corps(depub, h_depub, self.secret_cycle_test)
        self.assertEqual(modifie["seance_uuid"], depublie["seance_uuid"])
        self.assertEqual(modifie["version"], depublie["version"])
        self.assertNotEqual(modifie["idempotency_key"], depublie["idempotency_key"])
        effets_v2 = list(boite_v2.effets)
        with self.assertRaisesRegex(RuntimeError, "Conflit de version"):
            boite_v2.recevoir(depub, h_depub)
        self.assertEqual(boite_v2.effets, effets_v2)

        boite_v3 = _BoiteMemoireDeTest(self.secret_test)
        boite_v3.recevoir(publication, h_publication)
        boite_v3.recevoir(depub, h_depub)
        boite_v3.recevoir(republ, h_republ)
        cloture_parsee = verifier_et_parser_corps(cloture, h_cloture, self.secret_test)
        republication = verifier_et_parser_corps(republ, h_republ, self.secret_cycle_test)
        self.assertEqual(cloture_parsee["seance_uuid"], republication["seance_uuid"])
        self.assertEqual(cloture_parsee["version"], republication["version"])
        self.assertNotEqual(
            cloture_parsee["idempotency_key"], republication["idempotency_key"],
        )
        effets_v3 = list(boite_v3.effets)
        with self.assertRaisesRegex(RuntimeError, "Conflit de version"):
            boite_v3.recevoir(cloture, h_cloture)
        self.assertEqual(boite_v3.effets, effets_v3)

    def test_annulation_v4_seule_ne_resout_pas_l_origine_metier(self):
        boite = _ReprogrammationOrigineMemoireDeTest(self.secret_cycle_test)
        reprogrammation, h_reprogrammation = self._vecteur_cycle("reprogrammation.json")
        annulation, h_annulation = self._vecteur_cycle("annulation.json")
        publication, h_publication = self._vecteur("publication.json")
        depub, h_depub = self._vecteur_cycle("depublication.json")
        republ, h_republ = self._vecteur_cycle("republication.json")
        evenement_reprog = verifier_et_parser_corps(
            reprogrammation, h_reprogrammation, self.secret_cycle_test,
        )
        origine = evenement_reprog["annulation"]["seance_origine_uuid"]

        self.assertEqual(
            boite.recevoir(reprogrammation, h_reprogrammation), "EN_ATTENTE_ORIGINE",
        )
        self.assertEqual(boite.evenements_observes, [])
        self.assertEqual(
            boite.en_attente_par_origine[origine][0]["seance_uuid"],
            evenement_reprog["seance_uuid"],
        )

        # Une annulation v4 isolée reste en attente : elle ne démontre pas
        # l'application ordonnée des versions 1 à 3.
        self.assertEqual(boite.recevoir(annulation, h_annulation), "EN_ATTENTE_VERSION")
        self.assertNotIn(origine, boite.annulees_resolues)
        self.assertEqual(boite.evenements_observes, [])
        self.assertEqual(
            boite.en_attente_par_version[origine][4]["event_type"],
            "SEANCE_ANNULEE",
        )

        self.assertEqual(boite.recevoir(publication, h_publication), "OBSERVE")
        self.assertEqual(boite.recevoir(depub, h_depub), "OBSERVE")
        self.assertEqual(
            boite.recevoir(republ, h_republ), "ANNULEE_ET_ORIGINE_RESOLUE",
        )
        self.assertIn(origine, boite.annulees_resolues)
        self.assertEqual(
            [e["event_type"] for e in boite.evenements_observes],
            [
                "SEANCE_PUBLIEE", "SEANCE_DEPUBLIEE", "SEANCE_PUBLIEE",
                "SEANCE_ANNULEE", "SEANCE_REPROGRAMMEE",
            ],
        )
        self.assertNotIn(origine, boite.en_attente_par_origine)
        self.assertEqual(boite.en_attente_par_version[origine], {})


if __name__ == "__main__":
    unittest.main()
