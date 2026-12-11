using System.Collections;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.SceneManagement;

/// <summary>
/// Runtime-built Mini Subway home screen. The set is temporary placeholder geometry.
/// The heroine uses the rigged prefab when heroPrefab is assigned (done by the scene generator),
/// otherwise the primitive mannequin is kept as a fallback.
/// </summary>
public class MiniSubwayHomeMenu : MonoBehaviour
{
    [Header("Héroïne")]
    [Tooltip("Prefab rigged et animé (Assets/Characters/Heroine/Prefabs/Heroine.prefab). Vide = mannequin provisoire.")]
    [SerializeField] private GameObject heroPrefab;
    [Tooltip("Échelle appliquée au prefab pour occuper la même place que l'ancien mannequin.")]
    [SerializeField] private float heroScale = 1.45f;
    [Tooltip("Orientation (Y) du prefab : 180 = face à la caméra du menu.")]
    [SerializeField] private float heroYaw = 180f;

    private readonly Color navy = new Color(0.035f, 0.085f, 0.145f);
    private readonly Color panel = new Color(0.075f, 0.145f, 0.22f, 0.98f);
    private readonly Color orange = new Color(1f, 0.48f, 0.12f);
    private readonly Color pale = new Color(0.88f, 0.93f, 0.97f);
    private readonly Color muted = new Color(0.65f, 0.75f, 0.83f);
    private Canvas canvas;
    private Font font;
    private GameObject modal;
    private Text reflexPrompt, reflexStatus, reflexTimer;
    private Coroutine reflexRoutine;
    private int reflexScore, expectedAction;
    private float promptStartedAt;
    private bool reflexRunning;

    private void Start()
    {
        Application.targetFrameRate = 60;
        Screen.orientation = ScreenOrientation.Portrait;
        BuildWorld();
        BuildCanvas();
        BuildHome();
    }

    private void BuildWorld()
    {
        Camera cam = Camera.main;
        if (cam == null)
        {
            GameObject cameraObject = new GameObject("Main Camera");
            cameraObject.tag = "MainCamera";
            cam = cameraObject.AddComponent<Camera>();
        }
        cam.transform.position = new Vector3(0f, 4.4f, -10.5f);
        cam.transform.rotation = Quaternion.Euler(13f, 0f, 0f);
        cam.fieldOfView = 48f;
        cam.clearFlags = CameraClearFlags.SolidColor;
        cam.backgroundColor = new Color(0.07f, 0.16f, 0.23f);
        cam.farClipPlane = 180f;

        RenderSettings.ambientLight = new Color(0.62f, 0.68f, 0.75f);
        RenderSettings.fog = true;
        RenderSettings.fogColor = new Color(0.24f, 0.36f, 0.43f);
        RenderSettings.fogDensity = 0.012f;

        GameObject sun = new GameObject("Menu Directional Light");
        Light light = sun.AddComponent<Light>();
        light.type = LightType.Directional;
        light.intensity = 1.15f;
        sun.transform.rotation = Quaternion.Euler(42f, -28f, 0f);

        Material ground = MakeMaterial(new Color(0.16f, 0.23f, 0.27f));
        Material rail = MakeMaterial(new Color(0.34f, 0.42f, 0.46f));
        Material sleeper = MakeMaterial(new Color(0.12f, 0.16f, 0.18f));
        Material wall = MakeMaterial(new Color(0.19f, 0.28f, 0.32f));
        Material warm = MakeMaterial(new Color(0.95f, 0.39f, 0.12f));

        CreatePrimitive("Track Bed", PrimitiveType.Cube, new Vector3(0f, -0.18f, 22f), new Vector3(8.5f, 0.35f, 58f), ground, null);
        for (int lane = -1; lane <= 1; lane++)
        {
            float x = lane * 2.25f;
            CreatePrimitive("Rail", PrimitiveType.Cube, new Vector3(x, 0.02f, 22f), new Vector3(0.12f, 0.12f, 58f), rail, null);
            CreatePrimitive("Rail", PrimitiveType.Cube, new Vector3(x + 0.72f, 0.02f, 22f), new Vector3(0.12f, 0.12f, 58f), rail, null);
        }
        for (int i = 0; i < 30; i++)
        {
            float z = -3f + i * 1.9f;
            CreatePrimitive("Sleeper", PrimitiveType.Cube, new Vector3(0f, -0.01f, z), new Vector3(5.8f, 0.12f, 0.22f), sleeper, null);
        }
        for (int side = -1; side <= 1; side += 2)
        {
            CreatePrimitive("Platform Edge", PrimitiveType.Cube, new Vector3(side * 4.25f, 0.12f, 19f), new Vector3(0.24f, 0.28f, 50f), warm, null);
            for (int i = 0; i < 9; i++)
            {
                float z = 8f + i * 5.2f;
                CreatePrimitive("Station Column", PrimitiveType.Cube, new Vector3(side * 5.4f, 2.1f, z), new Vector3(0.48f, 4.2f, 0.55f), wall, null);
                CreatePrimitive("Station Lamp", PrimitiveType.Cube, new Vector3(side * 5.4f, 4.35f, z), new Vector3(0.9f, 0.08f, 1.1f), warm, null);
            }
        }
        CreatePrimitive("Distant Station", PrimitiveType.Cube, new Vector3(0f, 3.2f, 48f), new Vector3(13f, 6.5f, 1.2f), wall, null);
        if (heroPrefab != null) BuildHero();
        else BuildTemporaryHero();
    }

    private void BuildHero()
    {
        GameObject hero = Instantiate(heroPrefab, new Vector3(0f, 0f, 2.2f), Quaternion.Euler(0f, heroYaw, 0f));
        hero.name = "Heroine (menu)";
        hero.transform.localScale = Vector3.one * heroScale;
        HeroineAnimator heroAnimator = hero.GetComponent<HeroineAnimator>();
        if (heroAnimator != null) heroAnimator.SetRunning(false); // Idle loop on the home screen
    }

    private void BuildTemporaryHero()
    {
        GameObject hero = new GameObject("TEMP - Hero placeholder (replace with rigged model)");
        hero.transform.position = new Vector3(0f, 0f, 2.2f);
        hero.transform.localScale = Vector3.one * 0.92f;
        Material jacket = MakeMaterial(new Color(0.09f, 0.18f, 0.31f));
        Material trousers = MakeMaterial(new Color(0.055f, 0.065f, 0.08f));
        Material skin = MakeMaterial(new Color(0.82f, 0.57f, 0.43f));
        Material hair = MakeMaterial(new Color(0.22f, 0.105f, 0.065f));
        Material boots = MakeMaterial(new Color(0.035f, 0.04f, 0.05f));
        Material belt = MakeMaterial(new Color(0.42f, 0.31f, 0.19f));

        CreatePrimitive("Torso", PrimitiveType.Capsule, new Vector3(0f, 1.35f, 0f), new Vector3(0.66f, 0.62f, 0.38f), jacket, hero.transform);
        CreatePrimitive("Head", PrimitiveType.Sphere, new Vector3(0f, 2.25f, 0f), new Vector3(0.53f, 0.64f, 0.48f), skin, hero.transform);
        CreatePrimitive("Hair", PrimitiveType.Sphere, new Vector3(0f, 2.48f, -0.06f), new Vector3(0.58f, 0.48f, 0.53f), hair, hero.transform);
        CreatePrimitive("Hair fringe", PrimitiveType.Sphere, new Vector3(0f, 2.38f, 0.22f), new Vector3(0.43f, 0.2f, 0.25f), hair, hero.transform);
        CreatePrimitive("Belt", PrimitiveType.Cube, new Vector3(0f, 0.88f, 0f), new Vector3(0.7f, 0.12f, 0.42f), belt, hero.transform);
        for (int side = -1; side <= 1; side += 2)
        {
            CreatePrimitive("Arm", PrimitiveType.Capsule, new Vector3(side * 0.47f, 1.38f, 0f), new Vector3(0.19f, 0.48f, 0.19f), jacket, hero.transform);
            CreatePrimitive("Hand", PrimitiveType.Sphere, new Vector3(side * 0.49f, 0.82f, 0.02f), new Vector3(0.16f, 0.18f, 0.15f), skin, hero.transform);
            CreatePrimitive("Leg", PrimitiveType.Capsule, new Vector3(side * 0.19f, 0.42f, 0f), new Vector3(0.23f, 0.48f, 0.25f), trousers, hero.transform);
            CreatePrimitive("Boot", PrimitiveType.Cube, new Vector3(side * 0.19f, 0.1f, 0.13f), new Vector3(0.28f, 0.2f, 0.42f), boots, hero.transform);
        }
        hero.AddComponent<MenuHeroIdle>();
    }

    private void BuildCanvas()
    {
        GameObject go = new GameObject("Mini Subway UI", typeof(RectTransform), typeof(Canvas), typeof(CanvasScaler), typeof(GraphicRaycaster));
        canvas = go.GetComponent<Canvas>();
        canvas.renderMode = RenderMode.ScreenSpaceOverlay;
        CanvasScaler scaler = go.GetComponent<CanvasScaler>();
        scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
        scaler.referenceResolution = new Vector2(1080f, 1920f);
        scaler.matchWidthOrHeight = 0.5f;
        font = Resources.GetBuiltinResource<Font>("Arial.ttf");

        if (FindFirstObjectByType<UnityEngine.EventSystems.EventSystem>() == null)
            new GameObject("EventSystem", typeof(UnityEngine.EventSystems.EventSystem), typeof(UnityEngine.EventSystems.StandaloneInputModule));
    }

    private void BuildHome()
    {
        RectTransform root = canvas.transform as RectTransform;
        AddPanel(root, "Top shade", new Vector2(0f, 0.82f), Vector2.one, new Color(navy.r, navy.g, navy.b, 0.72f));
        AddText(root, "MINI", 54, FontStyle.Bold, pale, new Vector2(0.07f, 0.925f), new Vector2(0.30f, 0.985f), TextAnchor.MiddleLeft);
        AddText(root, "SUBWAY", 54, FontStyle.Bold, orange, new Vector2(0.30f, 0.925f), new Vector2(0.73f, 0.985f), TextAnchor.MiddleLeft);
        AddText(root, "TON PARCOURS • TES RÉFLEXES", 20, FontStyle.Bold, pale, new Vector2(0.08f, 0.89f), new Vector2(0.75f, 0.925f), TextAnchor.MiddleLeft);
        AddPill(root, "NIVEAU 01", new Vector2(0.73f, 0.91f), new Vector2(0.94f, 0.96f));

        AddText(root, "PRÊTE À RELEVER LE DÉFI ?", 36, FontStyle.Bold, pale, new Vector2(0.06f, 0.68f), new Vector2(0.94f, 0.74f), TextAnchor.MiddleCenter);
        AddText(root, "Cours, observe et réagis au bon moment.", 23, FontStyle.Normal, pale, new Vector2(0.08f, 0.645f), new Vector2(0.92f, 0.685f), TextAnchor.MiddleCenter);

        AddPanel(root, "Bottom glass panel", new Vector2(0.045f, 0.045f), new Vector2(0.955f, 0.39f), new Color(0.025f, 0.065f, 0.11f, 0.91f));
        AddText(root, "CHOISIS TON ACTIVITÉ", 23, FontStyle.Bold, muted, new Vector2(0.09f, 0.345f), new Vector2(0.91f, 0.38f), TextAnchor.MiddleLeft);
        AddButton(root, "JOUER", "Lancer le parcours", new Vector2(0.09f, 0.265f), new Vector2(0.91f, 0.335f), orange, navy, OnPlayClicked, 31);
        AddButton(root, "APPRENDRE LES COMMANDES", "4 gestes essentiels", new Vector2(0.09f, 0.17f), new Vector2(0.49f, 0.245f), new Color(0.12f, 0.24f, 0.34f), pale, ShowControls, 21);
        AddButton(root, "ENTRAÎNER MES RÉFLEXES", "Défi rapide", new Vector2(0.51f, 0.17f), new Vector2(0.91f, 0.245f), new Color(0.12f, 0.24f, 0.34f), pale, ShowReflexIntro, 20);
        AddText(root, "APPRENDS À ANTICIPER • PROGRESSE À TON RYTHME", 16, FontStyle.Bold, muted, new Vector2(0.08f, 0.085f), new Vector2(0.92f, 0.13f), TextAnchor.MiddleCenter);
        AddText(root, "MINI SUBWAY  •  VERSION DÉCOUVERTE", 14, FontStyle.Normal, muted, new Vector2(0.08f, 0.05f), new Vector2(0.92f, 0.08f), TextAnchor.MiddleCenter);
    }

    private void OnPlayClicked()
    {
        if (Application.CanStreamedLevelBeLoaded("Game"))
            SceneManager.LoadScene("Game");
        else
            ShowModal("LE PARCOURS ARRIVE", "La scène de jeu sera activée à l'étape suivante. En attendant, découvre les commandes et entraîne tes réflexes.", "DÉCOUVRIR LES COMMANDES", ShowControls);
    }

    private void ShowControls()
    {
        StopReflex();
        OpenModal("LES 4 COMMANDES", "Observe le geste, puis reproduis-le pendant la course.");
        string[] commands = { "←  GAUCHE", "DROITE  →", "↑  SAUTER", "↓  GLISSER" };
        string[] explanations = { "Changer vers la voie de gauche", "Changer vers la voie de droite", "Passer au-dessus d'un obstacle bas", "Passer sous une barrière" };
        for (int i = 0; i < commands.Length; i++) AddInstructionRow(commands[i], explanations[i], i);
        AddModalButton("M'ENTRAÎNER", ShowReflexIntro);
    }

    private void ShowReflexIntro()
    {
        StopReflex();
        OpenModal("DÉFI RÉFLEXES", "Pendant 20 secondes, observe la commande affichée et touche le bon bouton le plus vite possible.");
        AddModalButton("COMMENCER LE DÉFI", StartReflex);
    }

    private void StartReflex()
    {
        OpenModal("DÉFI RÉFLEXES", "Touche le bouton correspondant au geste affiché.");
        reflexPrompt = AddText(modal.transform, "PRÊTE ?", 52, FontStyle.Bold, orange, new Vector2(0.08f, 0.59f), new Vector2(0.92f, 0.78f), TextAnchor.MiddleCenter);
        reflexTimer = AddText(modal.transform, "20 s", 24, FontStyle.Bold, pale, new Vector2(0.08f, 0.52f), new Vector2(0.92f, 0.59f), TextAnchor.MiddleCenter);
        reflexStatus = AddText(modal.transform, "Score : 0", 20, FontStyle.Bold, muted, new Vector2(0.08f, 0.46f), new Vector2(0.92f, 0.52f), TextAnchor.MiddleCenter);
        string[] labels = { "GAUCHE", "DROITE", "SAUTER", "GLISSER" };
        for (int i = 0; i < 4; i++)
        {
            int action = i;
            float xMin = (i % 2 == 0) ? 0.08f : 0.52f;
            float xMax = (i % 2 == 0) ? 0.48f : 0.92f;
            float yMin = (i < 2) ? 0.29f : 0.18f;
            float yMax = (i < 2) ? 0.39f : 0.28f;
            AddButton(modal.transform, labels[i], "", new Vector2(xMin, yMin), new Vector2(xMax, yMax), new Color(0.12f, 0.24f, 0.34f), pale, () => AnswerReflex(action), 20);
        }
        reflexScore = 0;
        reflexRunning = true;
        reflexRoutine = StartCoroutine(ReflexCountdown());
    }

    private IEnumerator ReflexCountdown()
    {
        float remaining = 20f;
        NextReflexPrompt();
        while (remaining > 0f)
        {
            remaining -= Time.unscaledDeltaTime;
            if (reflexTimer != null) reflexTimer.text = Mathf.CeilToInt(Mathf.Max(0f, remaining)) + " s";
            yield return null;
        }
        reflexRunning = false;
        reflexRoutine = null;
        if (reflexPrompt != null) reflexPrompt.text = "DÉFI TERMINÉ";
        if (reflexStatus != null) reflexStatus.text = "Ton score : " + reflexScore + " bonnes réponses";
        if (reflexTimer != null) reflexTimer.text = "Bravo pour ta participation !";
    }

    private void NextReflexPrompt()
    {
        expectedAction = Random.Range(0, 4);
        string[] prompts = { "←  GAUCHE", "DROITE  →", "↑  SAUTER", "↓  GLISSER" };
        if (reflexPrompt != null) reflexPrompt.text = prompts[expectedAction];
        promptStartedAt = Time.unscaledTime;
    }

    private void AnswerReflex(int action)
    {
        if (!reflexRunning) return;
        if (action == expectedAction)
        {
            reflexScore++;
            float reaction = Time.unscaledTime - promptStartedAt;
            if (reflexStatus != null) reflexStatus.text = "Correct ! " + reaction.ToString("0.00") + " s  •  Score : " + reflexScore;
            NextReflexPrompt();
        }
        else if (reflexStatus != null) reflexStatus.text = "Essaie encore : observe le symbole.";
    }

    private void StopReflex()
    {
        reflexRunning = false;
        if (reflexRoutine != null) { StopCoroutine(reflexRoutine); reflexRoutine = null; }
    }

    private void OpenModal(string title, string body)
    {
        if (modal != null) Destroy(modal);
        modal = new GameObject("Learning modal", typeof(RectTransform), typeof(Image));
        modal.transform.SetParent(canvas.transform, false);
        RectTransform rect = modal.GetComponent<RectTransform>();
        rect.anchorMin = new Vector2(0.045f, 0.12f);
        rect.anchorMax = new Vector2(0.955f, 0.84f);
        rect.offsetMin = rect.offsetMax = Vector2.zero;
        modal.GetComponent<Image>().color = panel;
        AddText(modal.transform, title, 31, FontStyle.Bold, pale, new Vector2(0.07f, 0.86f), new Vector2(0.93f, 0.96f), TextAnchor.MiddleCenter);
        AddText(modal.transform, body, 19, FontStyle.Normal, muted, new Vector2(0.09f, 0.76f), new Vector2(0.91f, 0.86f), TextAnchor.MiddleCenter);
        AddButton(modal.transform, "FERMER", "", new Vector2(0.72f, 0.025f), new Vector2(0.94f, 0.095f), new Color(0.19f, 0.29f, 0.37f), pale, CloseModal, 17);
    }

    private void ShowModal(string title, string body, string buttonLabel, UnityEngine.Events.UnityAction action)
    {
        OpenModal(title, body);
        AddModalButton(buttonLabel, action);
    }

    private void AddInstructionRow(string command, string explanation, int index)
    {
        float top = 0.735f - index * 0.135f;
        AddPanel(modal.transform, "Instruction row", new Vector2(0.07f, top - 0.105f), new Vector2(0.93f, top), new Color(0.11f, 0.20f, 0.28f, 1f));
        AddText(modal.transform, command, 20, FontStyle.Bold, orange, new Vector2(0.10f, top - 0.075f), new Vector2(0.42f, top - 0.025f), TextAnchor.MiddleLeft);
        AddText(modal.transform, explanation, 16, FontStyle.Normal, pale, new Vector2(0.43f, top - 0.075f), new Vector2(0.90f, top - 0.025f), TextAnchor.MiddleLeft);
    }

    private void AddModalButton(string label, UnityEngine.Events.UnityAction action)
    {
        AddButton(modal.transform, label, "", new Vector2(0.08f, 0.12f), new Vector2(0.68f, 0.22f), orange, navy, action, 20);
    }

    private void CloseModal()
    {
        StopReflex();
        if (modal != null) Destroy(modal);
        modal = null;
    }

    private GameObject AddPanel(Transform parent, string name, Vector2 anchorMin, Vector2 anchorMax, Color color)
    {
        GameObject go = new GameObject(name, typeof(RectTransform), typeof(Image));
        go.transform.SetParent(parent, false);
        RectTransform rect = go.GetComponent<RectTransform>();
        rect.anchorMin = anchorMin; rect.anchorMax = anchorMax;
        rect.offsetMin = rect.offsetMax = Vector2.zero;
        go.GetComponent<Image>().color = color;
        return go;
    }

    private Text AddText(Transform parent, string value, int size, FontStyle style, Color color,
        Vector2 anchorMin, Vector2 anchorMax, TextAnchor alignment)
    {
        GameObject go = new GameObject("Text - " + value, typeof(RectTransform), typeof(Text));
        go.transform.SetParent(parent, false);
        RectTransform rect = go.GetComponent<RectTransform>();
        rect.anchorMin = anchorMin; rect.anchorMax = anchorMax;
        rect.offsetMin = rect.offsetMax = Vector2.zero;
        Text text = go.GetComponent<Text>();
        text.font = font; text.text = value; text.fontSize = size;
        text.fontStyle = style; text.color = color; text.alignment = alignment;
        text.horizontalOverflow = HorizontalWrapMode.Wrap;
        text.verticalOverflow = VerticalWrapMode.Truncate;
        text.raycastTarget = false;
        return text;
    }

    private Button AddButton(Transform parent, string title, string subtitle, Vector2 anchorMin,
        Vector2 anchorMax, Color background, Color foreground, UnityEngine.Events.UnityAction action, int titleSize)
    {
        GameObject go = new GameObject("Button - " + title, typeof(RectTransform), typeof(Image), typeof(Button));
        go.transform.SetParent(parent, false);
        RectTransform rect = go.GetComponent<RectTransform>();
        rect.anchorMin = anchorMin; rect.anchorMax = anchorMax;
        rect.offsetMin = rect.offsetMax = Vector2.zero;
        Image image = go.GetComponent<Image>();
        image.color = background;
        Button button = go.GetComponent<Button>();
        button.targetGraphic = image;
        button.onClick.AddListener(action);
        if (string.IsNullOrEmpty(subtitle))
            AddText(go.transform, title, titleSize, FontStyle.Bold, foreground, new Vector2(0.04f, 0.05f), new Vector2(0.96f, 0.95f), TextAnchor.MiddleCenter);
        else
        {
            AddText(go.transform, title, titleSize, FontStyle.Bold, foreground, new Vector2(0.04f, 0.42f), new Vector2(0.96f, 0.94f), TextAnchor.MiddleCenter);
            AddText(go.transform, subtitle, 15, FontStyle.Normal, foreground, new Vector2(0.04f, 0.08f), new Vector2(0.96f, 0.45f), TextAnchor.MiddleCenter);
        }
        return button;
    }

    private void AddPill(Transform parent, string label, Vector2 anchorMin, Vector2 anchorMax)
    {
        GameObject pill = AddPanel(parent, "Level badge", anchorMin, anchorMax, orange);
        AddText(pill.transform, label, 16, FontStyle.Bold, navy, new Vector2(0.04f, 0.05f), new Vector2(0.96f, 0.95f), TextAnchor.MiddleCenter);
    }

    private GameObject CreatePrimitive(string name, PrimitiveType type, Vector3 position, Vector3 scale, Material material, Transform parent)
    {
        GameObject go = GameObject.CreatePrimitive(type);
        go.name = name; go.transform.position = position; go.transform.localScale = scale;
        if (parent != null) go.transform.SetParent(parent, true);
        Renderer renderer = go.GetComponent<Renderer>();
        renderer.sharedMaterial = material;
        Collider collider = go.GetComponent<Collider>();
        if (collider != null) Destroy(collider);
        return go;
    }

    private Material MakeMaterial(Color color)
    {
        Shader shader = Shader.Find("Universal Render Pipeline/Lit");
        if (shader == null) shader = Shader.Find("Standard");
        Material material = new Material(shader);
        material.color = color;
        return material;
    }
}

public class MenuHeroIdle : MonoBehaviour
{
    private Vector3 startPosition;
    private void Start() { startPosition = transform.position; }
    private void Update()
    {
        transform.position = startPosition + Vector3.up * (Mathf.Sin(Time.time * 1.4f) * 0.045f);
        transform.rotation = Quaternion.Euler(0f, Mathf.Sin(Time.time * 0.45f) * 5f, 0f);
    }
}