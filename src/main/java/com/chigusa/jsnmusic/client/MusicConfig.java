package com.chigusa.jsnmusic.client;

import com.chigusa.jsnmusic.JsnMusic;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.mojang.logging.LogUtils;
import net.minecraft.core.Holder;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.Resource;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.tags.TagKey;
import net.minecraft.world.level.biome.Biome;

import java.io.Reader;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

/**
 * assets/jsn_music/music.json を読む（リソースパックで上書きできる）。
 *  groups は上から順に見て、最初に当てはまった曲を流す。"#" で始まるとバイオームのタグ。
 */
public final class MusicConfig {
    public record Group(String track, List<ResourceKey<Biome>> biomes, List<TagKey<Biome>> tags) {
        boolean matches(Holder<Biome> b) {
            for (ResourceKey<Biome> k : biomes) if (b.is(k)) return true;
            for (TagKey<Biome> t : tags) if (b.is(t)) return true;
            return false;
        }
    }

    public static boolean replaceVanilla = true, muteRecords = true;
    public static String fallback = "", menu = "", nether = "", end = "";
    public static final List<Group> GROUPS = new ArrayList<>();

    static void load(ResourceManager rm) {
        Library.reloadNames();
        GROUPS.clear();
        replaceVanilla = true;
        muteRecords = true;
        fallback = menu = nether = end = "";
        ResourceLocation id = ResourceLocation.fromNamespaceAndPath(JsnMusic.MODID, "music.json");
        Optional<Resource> res = rm.getResource(id);
        if (res.isEmpty()) return;
        try (Reader r = res.get().openAsReader()) {
            JsonObject o = JsonParser.parseReader(r).getAsJsonObject();
            if (o.has("replace_vanilla")) replaceVanilla = o.get("replace_vanilla").getAsBoolean();
            if (o.has("mute_records")) muteRecords = o.get("mute_records").getAsBoolean();
            fallback = track(o, "default");
            menu = track(o, "menu");
            nether = track(o, "nether");
            end = track(o, "end");
            if (o.has("groups")) for (JsonElement e : o.getAsJsonArray("groups")) {
                JsonObject g = e.getAsJsonObject();
                List<ResourceKey<Biome>> bs = new ArrayList<>();
                List<TagKey<Biome>> ts = new ArrayList<>();
                JsonArray arr = g.getAsJsonArray("biomes");
                if (arr != null) for (JsonElement b : arr) {
                    String s = b.getAsString();
                    if (s.startsWith("#")) ts.add(TagKey.create(Registries.BIOME, ResourceLocation.parse(s.substring(1))));
                    else bs.add(ResourceKey.create(Registries.BIOME, ResourceLocation.parse(s)));
                }
                GROUPS.add(new Group(track(g, "track"), bs, ts));
            }
        } catch (Exception ex) {
            LogUtils.getLogger().warn("[jsn_music] music.json を読めませんでした", ex);
        }
    }

    private static String track(JsonObject o, String key) {
        if (!o.has(key)) return "";
        String s = o.get(key).getAsString();
        return s.isEmpty() || s.contains(":") ? s : JsnMusic.MODID + ":" + s;
    }

    public static String forBiome(Holder<Biome> b) {
        for (Group g : GROUPS) if (g.matches(b)) return g.track();
        return "";
    }

    private MusicConfig() {}
}
