package com.chigusa.jsnmusic.client;

import com.chigusa.jsnmusic.JsnMusic;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.mojang.logging.LogUtils;
import net.minecraft.client.Minecraft;
import net.minecraft.resources.ResourceLocation;

import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * 聴いた曲の記録（config/jsn_music_heard.txt）。スマホの音楽アプリ（jsn-Phone）が {@link #library()} を呼んで一覧に出す。
 * 曲の名前は assets/jsn_music/tracks.json（なければ曲のID）。
 */
public final class Library {
    private static Set<String> heard;
    private static JsonObject names;

    private static Path file() {
        return Minecraft.getInstance().gameDirectory.toPath().resolve("config").resolve("jsn_music_heard.txt");
    }

    private static Set<String> heard() {
        if (heard == null) {
            heard = new LinkedHashSet<>();
            try {
                if (Files.exists(file())) for (String l : Files.readAllLines(file(), StandardCharsets.UTF_8)) if (!l.isBlank()) heard.add(l.trim());
            } catch (Exception e) {
                LogUtils.getLogger().warn("[jsn_music] 聴いた曲の記録を読めませんでした", e);
            }
        }
        return heard;
    }

    /** 曲を聴いた（はじめてなら記録して true） */
    public static boolean mark(String track) {
        if (track == null || track.isEmpty() || !heard().add(track)) return false;
        try {
            Files.createDirectories(file().getParent());
            Files.write(file(), heard, StandardCharsets.UTF_8);
        } catch (Exception e) {
            LogUtils.getLogger().warn("[jsn_music] 聴いた曲の記録を書けませんでした", e);
        }
        return true;
    }

    static void reloadNames() {
        names = null;
    }

    private static JsonObject names() {
        if (names == null) {
            names = new JsonObject();
            try {
                var res = Minecraft.getInstance().getResourceManager().getResource(ResourceLocation.fromNamespaceAndPath(JsnMusic.MODID, "tracks.json"));
                if (res.isPresent()) try (Reader r = res.get().openAsReader()) {
                    names = JsonParser.parseReader(r).getAsJsonObject();
                }
            } catch (Exception e) {
                LogUtils.getLogger().warn("[jsn_music] tracks.json を読めませんでした", e);
            }
        }
        return names;
    }

    /** 曲の名前など：{ID（jsn_music:xxx）, 名前, ジャンル, 秒数} */
    public static String[] info(String track) {
        String key = track.startsWith(JsnMusic.MODID + ":") ? track.substring(JsnMusic.MODID.length() + 1) : track;
        JsonElement e = names().get(key);
        if (e != null && e.isJsonObject()) {
            JsonObject o = e.getAsJsonObject();
            return new String[]{track, o.has("title") ? o.get("title").getAsString() : key, o.has("genre") ? o.get("genre").getAsString() : "",
                    o.has("seconds") ? o.get("seconds").getAsString() : "90"};
        }
        return new String[]{track, key, "", "90"};
    }

    /** 聴いたことのある曲（聴いた順）。スマホから呼ぶ */
    public static List<String[]> library() {
        List<String[]> out = new ArrayList<>();
        for (String t : heard()) out.add(info(t));
        return out;
    }

    /** 全部の曲の数（tracks.json にあるもの）。「〇/〇曲」の表示用 */
    public static int total() {
        int n = 0;
        for (Map.Entry<String, JsonElement> e : names().entrySet()) if (e.getValue().isJsonObject()) n++;
        return n;
    }

    private Library() {}
}
