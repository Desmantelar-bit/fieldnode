from django.test import SimpleTestCase

from connectivity.radio_campaign import analyze, import_csv, packet_error_rate


CSV = """campaign_id,measurement_id,device_id,origin_device_id,destination_device_id,observed_at,origin_latitude,origin_longitude,destination_latitude,destination_longitude,distance_m,distance_method,environment_type,weather,sf,bandwidth_hz,antenna_height_m,rssi_dbm,snr_db,packets_transmitted,packets_received,packets_lost,reception_state,data_origin,schema_version,operator_notes,duplicate_packets,invalid_packets,ack_lost,repeated_point_id
camp,m1,o,o,g,2026-12-03T12:00:00-03:00,-23,-46,-23.001,-46.001,100,gnss,campo_aberto,seco,7,125000,1,-90,-5,5,4,1,intermitente,medido,1.0,,0,0,0,
"""


class RadioCampaignTests(SimpleTestCase):
    def test_per_sem_transmissao_e_ausente(self):
        self.assertIsNone(packet_error_rate(0, 0))
        self.assertEqual(packet_error_rate(5, 4), 20.0)

    def test_importacao_e_analise_preservam_proveniencia(self):
        report = import_csv(CSV)
        self.assertEqual(len(report.accepted), 1)
        self.assertEqual(report.accepted[0].data_origin, "medido")
        result = analyze(report.accepted)
        self.assertEqual(result["measured"], 1)
        self.assertEqual(result["groups"][0]["per_by_distance"][0]["per_percent"], 20.0)

    def test_linha_invalida_nao_e_descartada_silenciosamente(self):
        report = import_csv(CSV.replace(",100,gnss,", ",-1,gnss,"))
        self.assertEqual(len(report.accepted), 0)
        self.assertEqual(report.rejected[0]["row"], "2")
