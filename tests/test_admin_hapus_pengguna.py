def _ada(db, user_id):
    from app.models import User
    db.session.expire_all()
    return db.session.get(User, user_id) is not None


def test_hapus_dokter_tanpa_riwayat_berhasil(make_user, make_appt, login, db):
    admin, dokter, pasien = make_user("admin"), make_user("dokter"), make_user("pasien")
    appt = make_appt(pasien["patient_id"], dokter["doctor_id"], status="Dipanggil")
    r = login(admin).post(f"/admin/users/{dokter['user_id']}/remove")
    assert r.status_code == 302
    assert not _ada(db, dokter["user_id"])
    from app.models import Appointment
    assert db.session.get(Appointment, appt).doctor_id is None      # keluhan dilepas, bukan hilang


def test_hapus_pasien_dengan_pesanan_ditolak(make_user, make_medicine, login, db):
    admin, pasien = make_user("admin"), make_user("pasien")
    med = make_medicine()
    c = login(pasien)
    c.post(f"/keranjang/tambah/{med}", data={"qty": "1"})
    c.post("/checkout", data={"name": "Uji", "phone": "081234567890", "delivery": "ambil", "address": "", "notes": "", "payment": "klinik"})
    login(admin).post(f"/admin/users/{pasien['user_id']}/remove")
    assert _ada(db, pasien["user_id"])


def test_hapus_dokter_dengan_rekam_medis_ditolak(make_user, make_appt, make_record, login, db):
    admin, dokter, pasien = make_user("admin"), make_user("dokter"), make_user("pasien")
    make_record(pasien["patient_id"], dokter["doctor_id"], "Dx uji")
    login(admin).post(f"/admin/users/{dokter['user_id']}/remove")
    assert _ada(db, dokter["user_id"])


def test_admin_dan_diri_sendiri_tidak_bisa_dihapus(make_user, login, db):
    a1, a2 = make_user("admin"), make_user("admin")
    c = login(a1)
    c.post(f"/admin/users/{a1['user_id']}/remove")
    c.post(f"/admin/users/{a2['user_id']}/remove")
    assert _ada(db, a1["user_id"]) and _ada(db, a2["user_id"])


def test_nonaktifkan_menyimpan_data_dan_memblokir_login(make_user, login, app, db):
    from app.models import User
    admin, pasien = make_user("admin"), make_user("pasien")
    login(admin).post(f"/admin/users/{pasien['user_id']}/delete")
    db.session.expire_all()
    assert db.session.get(User, pasien["user_id"]).is_active is False
    c = app.test_client()
    c.post("/login", data={"email": pasien["email"], "password": pasien["password"]})
    assert c.get("/portal/").status_code == 302


def test_hanya_admin_boleh_menghapus(make_user, login, db):
    dokter, pasien = make_user("dokter"), make_user("pasien")
    assert login(dokter).post(f"/admin/users/{pasien['user_id']}/remove").status_code == 403
    assert _ada(db, pasien["user_id"])