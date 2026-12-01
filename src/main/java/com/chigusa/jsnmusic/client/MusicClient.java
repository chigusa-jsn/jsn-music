package com.chigusa.jsnmusic.client;

import com.chigusa.jsnmusic.Area;
import com.chigusa.jsnmusic.JsnMusic;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.core.Holder;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.ResourceManagerReloadListener;
import net.minecraft.sounds.Music;
import net.minecraft.sounds.Musics;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.level.Level;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientPlayerNetworkEvent;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RegisterClientReloadListenersEvent;
import net.neoforged.neoforge.client.event.SelectMusicEvent;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * どの曲を流すか決める。強い順に：
 *  1. /music force の曲  2. エリアの曲  3. バイオームの曲（ネザー・エンドはまとめて）  4. default
 * バイオームの曲は、境目を行ったり来たりしても切り替わりすぎないよう、5秒そこにいたら切り替える。
 */
@EventBusSubscriber(modid = JsnMusic.MODID, value = Dist.CLIENT)
public final class MusicClient {
    private static List<Area> areas = List.of();
    private static String forced = "";
    private static String chosen = "", pending = "";
    private static int pendingTicks;
    private static final Map<String, Music> CACHE = new HashMap<>();
    /** いま選んでいる曲（流れはじめたら「聴いた」に記録する） */
    private static String selected = "";
    private static boolean titleMarked;

    public static void areas(List<Area> list) {
        areas = list;
    }

    public static void force(String track) {
        forced = track == null ? "" : track;
    }

    public static String current() {
        return chosen;
    }

    private static Music music(String track, boolean quick) {
        return CACHE.computeIfAbsent(track + (quick ? "#q" : ""), k -> {
            SoundEvent ev = SoundEvent.createVariableRangeEvent(ResourceLocation.parse(track));
            // quick：すぐ切り替える（エリア・強制）。ふつう：曲のあいだに 1〜15 秒の休み
            return quick ? new Music(Holder.direct(ev), 20, 60, true) : new Music(Holder.direct(ev), 20, 300, true);
        });
    }

    /** エリア（いちばん小さい箱を優先） */
    private static Area areaAt(LocalPlayer p) {
        String dim = p.level().dimension().location().toString();
        Area best = null;
        for (Area a : areas)
            if (a.contains(dim, p.getX(), p.getY(), p.getZ()) && (best == null || a.volume() < best.volume())) best = a;
        return best;
    }

    private static String fieldTrack(LocalPlayer p) {
        Level lv = p.level();
        String b = MusicConfig.forBiome(lv.getBiome(p.blockPosition()));
        if (!b.isEmpty()) return b;
        if (lv.dimension() == Level.NETHER && !MusicConfig.nether.isEmpty()) return MusicConfig.nether;
        if (lv.dimension() == Level.END && !MusicConfig.end.isEmpty()) return MusicConfig.end;
        return MusicConfig.fallback;
    }

    @SubscribeEvent
    static void tick(ClientTickEvent.Post e) {
        LocalPlayer p = Minecraft.getInstance().player;
        if (p == null) return;
        if (!titleMarked) {   // タイトル画面の曲は、入った時点で聴いたことにする
            titleMarked = true;
            Library.mark(MusicConfig.menu);
        }
        if (p.tickCount % 20 == 0 && !selected.isEmpty()) {
            Music m = CACHE.get(selected + "#q");
            if (m == null) m = CACHE.get(selected);
            if (m != null && Minecraft.getInstance().getMusicManager().isPlayingMusic(m) && Library.mark(selected)) {
                p.displayClientMessage(net.minecraft.network.chat.Component.literal("§d♪ 新しい曲「" + Library.info(selected)[1] + "」を聴いた！ §7（スマホの音楽に入ったよ）"), true);
            }
        }
        if (p.tickCount % 5 != 0) return;
        String want = fieldTrack(p);
        if (want.equals(chosen)) {
            pending = "";
            return;
        }
        if (!want.equals(pending)) {
            pending = want;
            pendingTicks = 0;
        }
        pendingTicks += 5;
        if (chosen.isEmpty() || pendingTicks >= 100) {
            chosen = want;
            pending = "";
        }
    }

    @SubscribeEvent
    static void select(SelectMusicEvent e) {
        Music orig = e.getOriginalMusic();
        if (orig == Musics.CREDITS) return;   // エンドのスタッフロールはそのまま
        LocalPlayer p = Minecraft.getInstance().player;
        if (p == null) {
            if (!MusicConfig.menu.isEmpty()) e.setMusic(music(MusicConfig.menu, true));
            return;
        }
        if (!forced.isEmpty()) {
            selected = forced;
            e.setMusic(music(forced, true));
            return;
        }
        Area a = areaAt(p);
        if (a != null && !a.track().isEmpty()) {
            selected = a.track();
            e.setMusic(music(a.track(), true));
            return;
        }
        selected = chosen;
        if (!chosen.isEmpty()) e.setMusic(music(chosen, false));
        else if (MusicConfig.replaceVanilla) e.setMusic(null);
    }

    /** バニラのレコード（minecraft:music_disc.*）は鳴らさない。音ブロックや、ほかのMODのレコードはそのまま */
    @SubscribeEvent
    static void sound(net.neoforged.neoforge.client.event.sound.PlaySoundEvent e) {
        if (!MusicConfig.muteRecords || e.getSound() == null) return;
        ResourceLocation id = e.getSound().getLocation();
        if (id.getNamespace().equals("minecraft") && id.getPath().startsWith("music_disc.")) e.setSound(null);
    }

    @SubscribeEvent
    static void logout(ClientPlayerNetworkEvent.LoggingOut e) {
        areas = List.of();
        forced = "";
        chosen = pending = selected = "";
    }

    @EventBusSubscriber(modid = JsnMusic.MODID, value = Dist.CLIENT, bus = EventBusSubscriber.Bus.MOD)
    static final class Reload {
        @SubscribeEvent
        static void reload(RegisterClientReloadListenersEvent e) {
            e.registerReloadListener((ResourceManagerReloadListener) MusicConfig::load);
        }
    }

    private MusicClient() {}
}
