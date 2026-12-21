from matiz.cena import DE_COCO, GRUPOS, grupo_de

PAREDE, ASSENTO = GRUPOS.index("Parede"), GRUPOS.index("Assento")


def test_grupos_do_coco():
    assert grupo_de("wall-brick") == grupo_de("wall-other-merged") == PAREDE
    assert grupo_de("couch") == ASSENTO
    assert grupo_de("kite") == 0
    assert set(DE_COCO.values()) == set(range(1, len(GRUPOS)))
