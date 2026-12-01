package com.chigusa.jsnmusic;

import io.netty.buffer.ByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.network.PacketDistributor;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;
import net.neoforged.neoforge.network.registration.PayloadRegistrar;

import java.util.List;

/** サーバー → クライアント：エリアの一覧と、強制で流す曲 */
public final class MusicNet {

    public record Areas(List<Area> areas) implements CustomPacketPayload {
        public static final Type<Areas> TYPE = new Type<>(ResourceLocation.fromNamespaceAndPath(JsnMusic.MODID, "areas"));
        public static final StreamCodec<ByteBuf, Areas> CODEC = Area.CODEC.apply(ByteBufCodecs.list()).map(Areas::new, Areas::areas);

        @Override
        public Type<Areas> type() {
            return TYPE;
        }
    }

    /** track が空なら強制を解除 */
    public record Force(String track) implements CustomPacketPayload {
        public static final Type<Force> TYPE = new Type<>(ResourceLocation.fromNamespaceAndPath(JsnMusic.MODID, "force"));
        public static final StreamCodec<ByteBuf, Force> CODEC = ByteBufCodecs.STRING_UTF8.map(Force::new, Force::track);

        @Override
        public Type<Force> type() {
            return TYPE;
        }
    }

    static void register(RegisterPayloadHandlersEvent e) {
        PayloadRegistrar r = e.registrar("1").optional();
        r.playToClient(Areas.TYPE, Areas.CODEC, (p, ctx) -> ctx.enqueueWork(() -> com.chigusa.jsnmusic.client.MusicClient.areas(p.areas())));
        r.playToClient(Force.TYPE, Force.CODEC, (p, ctx) -> ctx.enqueueWork(() -> com.chigusa.jsnmusic.client.MusicClient.force(p.track())));
    }

    static void onLogin(PlayerEvent.PlayerLoggedInEvent e) {
        if (e.getEntity() instanceof ServerPlayer p) send(p);
    }

    static void onChangeDim(PlayerEvent.PlayerChangedDimensionEvent e) {
        if (e.getEntity() instanceof ServerPlayer p) send(p);
    }

    /** jsn-Music を入れていない人には送らない（入れていなくてもサーバーに入れる） */
    static boolean has(ServerPlayer p) {
        return p.connection.hasChannel(Areas.TYPE);
    }

    static void send(ServerPlayer p) {
        if (has(p)) PacketDistributor.sendToPlayer(p, new Areas(List.copyOf(AreaData.get(p.server).areas)));
    }

    static void sendAll(MinecraftServer server) {
        for (ServerPlayer p : server.getPlayerList().getPlayers()) send(p);
    }

    /** ほかのMOD（パーティーダンジョンなど）からも呼べる：曲を強制で流す。null か空で解除 */
    public static void force(ServerPlayer p, String track) {
        if (has(p)) PacketDistributor.sendToPlayer(p, new Force(track == null ? "" : MusicCommands.trackId(track)));
    }

    private MusicNet() {}
}
