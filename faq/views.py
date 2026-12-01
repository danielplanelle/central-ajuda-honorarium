import unicodedata

from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, render

from .models import Artigo, Categoria


def normalizar_busca(texto):
    texto = unicodedata.normalize("NFD", texto).casefold()
    return "".join(
        caractere
        for caractere in texto
        if not unicodedata.combining(caractere)
    )


@login_required
def inicio(request):
    # Categorias ativas que tenham ao menos 1 artigo publicado,
    # já com a contagem de artigos (uma única consulta).
    categorias = (
        Categoria.objects.filter(ativa=True)
        .annotate(
            total=Count(
                "artigos",
                filter=Q(artigos__status=Artigo.Status.PUBLICADO),
            )
        )
        .filter(total__gt=0)
        .order_by("nome")
    )
    destaques = (
        Artigo.objects.filter(
            status=Artigo.Status.PUBLICADO,
            destaque=True,
            categoria__ativa=True,
        )
        .select_related("categoria")
        .order_by("pergunta")[:4]
    )
    return render(
        request,
        "faq/inicio.html",
        {"categorias": categorias, "destaques": destaques},
    )


@login_required
def busca(request):
    consulta = request.GET.get("q", "").strip()
    termos = normalizar_busca(consulta).split()
    resultados = []

    if termos:
        artigos = Artigo.objects.filter(
            status=Artigo.Status.PUBLICADO,
            categoria__ativa=True,
        ).select_related("categoria").order_by("pergunta")

        for artigo in artigos:
            texto = " ".join(
                (
                    artigo.pergunta,
                    artigo.resposta,
                    artigo.palavras_chave,
                    artigo.passo_a_passo,
                    artigo.categoria.nome,
                )
            )
            texto_normalizado = normalizar_busca(texto)
            if all(termo in texto_normalizado for termo in termos):
                resultados.append(artigo)

    return render(
        request,
        "faq/busca.html",
        {"consulta": consulta, "resultados": resultados},
    )


@login_required
def categoria(request, categoria_id):
    categoria = get_object_or_404(Categoria, pk=categoria_id, ativa=True)
    artigos = categoria.artigos.filter(
        status=Artigo.Status.PUBLICADO
    ).order_by("pergunta")
    pagina = Paginator(artigos, 10).get_page(request.GET.get("page"))
    return render(
        request,
        "faq/categoria.html",
        {"categoria": categoria, "pagina": pagina},
    )


@login_required
def artigo(request, artigo_id):
    artigo = get_object_or_404(
        Artigo.objects.select_related("categoria"),
        pk=artigo_id,
        status=Artigo.Status.PUBLICADO,
        categoria__ativa=True,
    )
    relacionados = (
        Artigo.objects.filter(
            categoria=artigo.categoria,
            status=Artigo.Status.PUBLICADO,
        )
        .exclude(pk=artigo.pk)
        .order_by("pergunta")[:5]
    )
    return render(
        request,
        "faq/artigo.html",
        {"artigo": artigo, "relacionados": relacionados},
    )
